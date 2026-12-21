"""Daily count model and injury classifier: train 2023-2024, test 2025."""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from pandas.tseries.holiday import USFederalHolidayCalendar
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.preprocessing import OneHotEncoder

from . import config as cfg


def daily_frame(daily: pd.DataFrame) -> pd.DataFrame:
    d = daily.copy()
    d["day"] = pd.to_datetime(d["day"])
    full = pd.DataFrame({"day": pd.date_range(cfg.PERIOD_START, cfg.PERIOD_END, freq="D")})
    d = full.merge(d, on="day", how="left").fillna({"crashes": 0, "injury_crashes": 0})
    hol = USFederalHolidayCalendar().holidays(cfg.PERIOD_START, cfg.PERIOD_END)
    d["year"], d["month"], d["weekday"] = d["day"].dt.year, d["day"].dt.month, d["day"].dt.dayofweek
    d["holiday"] = d["day"].isin(hol).astype(int)
    return d


def fit_count_model(d: pd.DataFrame):
    train = d[d["year"].isin(cfg.TRAIN_YEARS)]
    test = d[d["year"] == cfg.TEST_YEAR].copy()
    f = "crashes ~ C(weekday) + C(month) + holiday"
    pois = smf.glm(f, data=train, family=sm.families.Poisson()).fit()
    dispersion = float(pois.pearson_chi2 / pois.df_resid)
    model, family = pois, "Poisson"
    if dispersion > 1.5:
        mu = pois.fittedvalues
        alpha = float(max(1e-6, (((train["crashes"] - mu) ** 2 - mu) / mu**2).mean()))
        model = smf.glm(f, data=train, family=sm.families.NegativeBinomial(alpha=alpha)).fit()
        family = f"Negative binomial (alpha {alpha:.4f})"
    test["predicted"] = model.predict(test)
    last = train[train["year"] == max(cfg.TRAIN_YEARS)]
    base = last.groupby(["weekday", "month"])["crashes"].mean().rename("baseline")
    test = test.join(base, on=["weekday", "month"])
    err = {
        "family": family, "dispersion_poisson": dispersion,
        "train_years": f"{min(cfg.TRAIN_YEARS)}-{max(cfg.TRAIN_YEARS)}", "test_year": cfg.TEST_YEAR,
        "mae": _mae(test["crashes"], test["predicted"]), "rmse": _rmse(test["crashes"], test["predicted"]),
        "mean_error": float((test["predicted"] - test["crashes"]).mean()),
        "mae_baseline": _mae(test["crashes"], test["baseline"]),
        "rmse_baseline": _rmse(test["crashes"], test["baseline"]),
        "mean_test_crashes_per_day": float(test["crashes"].mean()),
    }
    err["mape"] = float((abs(test["predicted"] - test["crashes"]) / test["crashes"].clip(lower=1)).mean())
    return model, test, err


def _mae(y, p):
    return float(np.mean(np.abs(np.asarray(y) - np.asarray(p))))


def _rmse(y, p):
    return float(np.sqrt(np.mean((np.asarray(y) - np.asarray(p)) ** 2)))


FEATURES = ["hour", "weekday", "month", "borough", "vehicle_group_1", "vehicle_group_2"]


def classifier_frame(df: pd.DataFrame) -> pd.DataFrame:
    d = df[df["hour"].notna()].copy()
    d["hour"] = d["hour"].astype(int).astype(str)
    d["weekday"] = d["weekday"].astype(str)
    d["month"] = d["month"].astype(str)
    d["borough"] = d["borough_filled"].fillna("Not known")
    d["y"] = d["injury"].astype(int)
    return d[FEATURES + ["y", "year"]]


def fit_classifier(d: pd.DataFrame, n_boot: int = 500, seed: int = cfg.SEED):
    train = d[d["year"].isin(cfg.TRAIN_YEARS)]
    test = d[d["year"] == cfg.TEST_YEAR].copy()
    enc = OneHotEncoder(handle_unknown="ignore", min_frequency=30)
    Xtr, Xte = enc.fit_transform(train[FEATURES]), enc.transform(test[FEATURES])
    clf = LogisticRegression(max_iter=3000, C=1.0).fit(Xtr, train["y"])
    test["p_model"] = clf.predict_proba(Xte)[:, 1]
    last = train[train["year"] == max(cfg.TRAIN_YEARS)]
    rate = last.groupby(["hour", "borough"])["y"].mean().rename("p_baseline")
    test = test.join(rate, on=["hour", "borough"])
    test["p_baseline"] = test["p_baseline"].fillna(last["y"].mean()).clip(1e-4, 1 - 1e-4)
    y = test["y"].to_numpy()
    rng = np.random.default_rng(seed)
    aucs = []
    for _ in range(n_boot):
        i = rng.integers(0, len(y), len(y))
        if y[i].min() != y[i].max():
            aucs.append(roc_auc_score(y[i], test["p_model"].to_numpy()[i]))
    err = {
        "train_years": f"{min(cfg.TRAIN_YEARS)}-{max(cfg.TRAIN_YEARS)}", "test_year": cfg.TEST_YEAR,
        "n_train": len(train), "n_test": len(test), "test_injury_share": float(y.mean()),
        "auc": float(roc_auc_score(y, test["p_model"])),
        "auc_95ci": [float(np.percentile(aucs, 2.5)), float(np.percentile(aucs, 97.5))],
        "auc_baseline": float(roc_auc_score(y, test["p_baseline"])),
        "brier": float(brier_score_loss(y, test["p_model"])),
        "brier_baseline": float(brier_score_loss(y, test["p_baseline"])),
        "log_loss": float(log_loss(y, test["p_model"])),
        "log_loss_baseline": float(log_loss(y, test["p_baseline"])),
    }
    err["brier_skill_vs_baseline"] = 1 - err["brier"] / err["brier_baseline"]
    return clf, enc, test, err


def calibration_table(y, p, bins: int = 10) -> pd.DataFrame:
    q = pd.qcut(p, bins, labels=False, duplicates="drop")
    return (pd.DataFrame({"y": y, "p": p, "bin": q}).groupby("bin")
            .agg(predicted=("p", "mean"), observed=("y", "mean"), n=("y", "size")).reset_index())


def where_it_fails(test: pd.DataFrame, by: str, min_n: int = cfg.MIN_CRASHES_GROUP) -> pd.DataFrame:
    """Groups where predicted and observed injury share differ most (calibration gap)."""
    g = (test.groupby(by).agg(n=("y", "size"), observed=("y", "mean"), predicted=("p_model", "mean"))
         .query("n >= @min_n").reset_index())
    g["gap_points"] = 100 * (g["predicted"] - g["observed"])
    return g.reindex(g["gap_points"].abs().sort_values(ascending=False).index).reset_index(drop=True)
