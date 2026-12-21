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
    rep["missing_injured_or_killed_count"] = int((df["number_of_persons_injured"].isna()
                                                  | df["number_of_persons_killed"].isna()).sum())
    parts = df[["number_of_pedestrians_injured", "number_of_cyclist_injured",
                "number_of_motorist_injured"]].fillna(0).sum(axis=1)
    rep["injured_subtotals_disagree"] = int((parts != df["persons_injured"]).sum())
    df["injury"] = (df["persons_injured"] + df["persons_killed"]) > 0
    df["severe"] = (df["persons_killed"] > 0) | (df["persons_injured"] >= C.SEVERE_MIN_INJURED)

    df["borough"] = _clean_text(df["borough"]).str.upper()
    bad_boro = df["borough"].notna() & ~df["borough"].isin(C.BOROUGHS)
    rep["unknown_borough_values_blanked"] = int(bad_boro.sum())
    df.loc[bad_boro, "borough"] = pd.NA
    for c in ("latitude", "longitude"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    ok = valid_coords(df["latitude"], df["longitude"])
    rep["coords_missing"] = int((df["latitude"].isna() | df["longitude"].isna()).sum())
    rep["coords_zero_or_outside_nyc"] = int((~ok).sum()) - rep["coords_missing"]
    df.loc[~ok, ["latitude", "longitude"]] = np.nan
    df["has_coords"] = ok
    df["zip_code"] = _clean_text(df["zip_code"])
    for raw, new in (("on_street_name", "on_street"), ("cross_street_name", "cross_street"),
                     ("off_street_name", "off_street")):
        df[new] = df[raw].map(normalise_street)
    df["borough_filled"], rep["borough_fill"] = fill_borough(df)

    for c in C.FACTOR_FIELDS:
        df[c] = _clean_text(df[c])
    for raw, new in zip(C.VEHICLE_FIELDS_RAW, C.VEHICLE_FIELDS):
        df[new] = _clean_text(df[raw])
    df["n_vehicles"] = df[C.VEHICLE_FIELDS].notna().sum(axis=1).astype(int)
    df["vehicle_group_1"] = classify_series(df["vehicle_type_1"])
    df["vehicle_group_2"] = classify_series(df["vehicle_type_2"]).where(df["n_vehicles"] >= 2, "No second vehicle")

    df = df.drop(columns=["crash_date", "crash_time", "on_street_name", "cross_street_name",
                          "off_street_name"] + C.VEHICLE_FIELDS_RAW)
    rep["rows_clean"] = len(df)
    rep["share_with_coords"] = float(df["has_coords"].mean())
    rep["share_with_intersection"] = float((df["on_street"].notna() & df["cross_street"].notna()).mean())
    return df.reset_index(drop=True), rep


def run(raw_dir: Path = C.DATA_RAW, out_dir: Path = C.DATA_PROCESSED) -> tuple[pd.DataFrame, dict]:
    manifest = json.loads((raw_dir / "manifest.json").read_text())
    df, rep = clean(read_raw(raw_dir / manifest["file"]))
    rep["manifest"] = manifest
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_dir / "crashes.parquet", index=False)
    (out_dir / "clean_report.json").write_text(json.dumps(rep, indent=2, default=str))
    return df, rep


if __name__ == "__main__":
    _, r = run()
    json.dump(r, sys.stdout, indent=2, default=str)
    print()
