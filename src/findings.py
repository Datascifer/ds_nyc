"""Draft the README findings from the saved tables."""
from __future__ import annotations

import pandas as pd

from . import config as C
from .metrics import wilson


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(C.TABLES / f"{name}.csv", comment="#")


def _per1000(k, n):
    p, lo, hi = wilson(k, n)
    return float(p * 1000), float(lo * 1000), float(hi * 1000)


def draft() -> str:
    boro = _read("injury_share_by_borough")
    city = _per1000(boro["injury_crashes"].sum(), boro["crashes"].sum())
