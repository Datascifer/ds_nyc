"""Run the metric queries in sql/ against the cleaned Parquet file with DuckDB."""
from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from . import config as C


def connect(parquet: Path = C.DATA_PROCESSED / "crashes.parquet", df: pd.DataFrame | None = None):
    con = duckdb.connect()
    if df is not None:
        con.register("crashes", df)
    else:
        path = str(parquet).replace("'", "''")
        con.execute(f"CREATE VIEW crashes AS SELECT * FROM read_parquet('{path}')")
    return con


def sql_text(name: str) -> str:
    return (C.SQL_DIR / f"{name}.sql").read_text()


def run_sql(con, name: str, **params) -> pd.DataFrame:
    sql = sql_text(name)
    used = {k: v for k, v in params.items() if f"${k}" in sql}
    return con.execute(sql, used).df() if used else con.execute(sql).df()


def wilson(k, n, z: float = 1.96):
    """95% Wilson interval for a proportion; works on arrays, safe for n = 0."""
    k, n = np.asarray(k, float), np.asarray(n, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        p = k / n
        den = 1 + z**2 / n
        centre = (p + z**2 / (2 * n)) / den
        half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return p, centre - half, centre + half


def add_interval(df: pd.DataFrame, k: str = "injury_crashes", n: str = "crashes", per: int = 1000) -> pd.DataFrame:
    p, lo, hi = wilson(df[k], df[n])
    return df.assign(**{f"per_{per}": p * per, f"per_{per}_lo": lo * per, f"per_{per}_hi": hi * per})
