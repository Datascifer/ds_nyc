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
