"""Draft the README findings from the saved tables."""
from __future__ import annotations

import pandas as pd

from . import config as C
from .metrics import wilson


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(C.TABLES / f"{name}.csv", comment="#")

