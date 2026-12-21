"""Load the raw CSV, check it against the expected schema, fix types, derive fields, write Parquet."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C
from .geo import fill_borough, valid_coords
from .graph import normalise_street
from .text import classify_series


class SchemaError(ValueError):
    pass


def _snake(c: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", c.strip().lower()).strip("_")


DISPLAY_TO_API = {"vehicle_type_code_1": "vehicle_type_code1", "vehicle_type_code_2": "vehicle_type_code2"}


def read_raw(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])
    df.columns = [DISPLAY_TO_API.get(_snake(c), _snake(c)) for c in df.columns]
    return df


def check_schema(df: pd.DataFrame) -> list[str]:
    missing = [c for c in C.API_FIELDS if c not in df.columns]
    if missing:
        raise SchemaError(f"columns missing from the raw file: {missing}. Got: {list(df.columns)}")
    return [c for c in df.columns if c not in C.API_FIELDS]  # extra columns (e.g. 'location') are ignored


def _clean_text(s: pd.Series) -> pd.Series:
    s = s.astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    return s.mask(s == "")


def clean(df: pd.DataFrame, start: str = C.PERIOD_START, end: str = C.PERIOD_END) -> tuple[pd.DataFrame, dict]:
    rep: dict = {"rows_raw": len(df)}
    rep["extra_columns_ignored"] = check_schema(df)
    df = df[C.API_FIELDS].copy()

    df["collision_id"] = _clean_text(df["collision_id"])
    rep["missing_collision_id"] = int(df["collision_id"].isna().sum())
    df = df.dropna(subset=["collision_id"])
    dup = df["collision_id"].duplicated()
    rep["duplicate_collision_id"] = int(dup.sum())
    df = df[~dup]

    date = pd.to_datetime(df["crash_date"], errors="coerce", format="mixed")
    tm = pd.to_datetime(df["crash_time"].str.strip(), errors="coerce", format="%H:%M")
    rep["unparsed_date"] = int(date.isna().sum())
    rep["unparsed_time"] = int(tm.isna().sum())
    df["crash_ts"] = date.dt.normalize() + pd.to_timedelta(tm.dt.hour.fillna(0), unit="h") \
        + pd.to_timedelta(tm.dt.minute.fillna(0), unit="m")
    df["date"] = date.dt.normalize()
    keep = df["date"].between(pd.Timestamp(start), pd.Timestamp(end))
    rep["outside_period_or_no_date"] = int((~keep).sum())
    df = df[keep].copy()
    df["hour"] = tm.loc[df.index].dt.hour.astype("Int64")
    df["year"] = df["date"].dt.year.astype(int)
    df["month"] = df["date"].dt.month.astype(int)
    df["weekday"] = df["date"].dt.dayofweek.astype(int)  # 0 = Monday
    df["is_weekend"] = df["weekday"] >= 5

    neg = 0
    for c in C.COUNT_FIELDS:
        v = pd.to_numeric(df[c], errors="coerce")
        neg += int((v < 0).sum())
        df[c] = v.mask(v < 0).astype("Int64")
    rep["negative_counts_blanked"] = neg
    df["persons_injured"] = df["number_of_persons_injured"].fillna(0).astype(int)
    df["persons_killed"] = df["number_of_persons_killed"].fillna(0).astype(int)
