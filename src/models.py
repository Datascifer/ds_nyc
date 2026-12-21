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
