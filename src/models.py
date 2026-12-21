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


