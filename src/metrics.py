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


