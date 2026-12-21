import numpy as np
import pandas as pd
import pytest

from src import config as C
from src.clean import SchemaError, check_schema, clean, read_raw


def test_missing_column_is_an_error(raw):
    with pytest.raises(SchemaError):
        check_schema(raw.drop(columns=["crash_time"]))


def test_website_export_names_are_accepted(raw, tmp_path):
    display = {c: c.upper().replace("_", " ") for c in raw.columns}
    display["vehicle_type_code1"] = "VEHICLE TYPE CODE 1"
    display["vehicle_type_code2"] = "VEHICLE TYPE CODE 2"
    display["collision_id"] = "COLLISION_ID"
    p = tmp_path / "export.csv"
    raw.head(50).rename(columns=display).to_csv(p, index=False)
    check_schema(read_raw(p))  # does not raise


def test_types_and_ranges(cleaned):
    df, _ = cleaned
    assert df["collision_id"].is_unique
    assert df["date"].between(pd.Timestamp(C.PERIOD_START), pd.Timestamp(C.PERIOD_END)).all()
    assert df["hour"].dropna().between(0, 23).all()
    for c in C.COUNT_FIELDS:
        assert (df[c].dropna() >= 0).all()
    xy = df.dropna(subset=["latitude"])
    assert xy["latitude"].between(C.LAT_MIN, C.LAT_MAX).all()
    assert xy["longitude"].between(C.LON_MIN, C.LON_MAX).all()
    assert set(df["borough"].dropna()) <= set(C.BOROUGHS)


def test_every_removed_value_is_counted(cleaned, raw):
    df, rep = cleaned
    assert rep["rows_raw"] == len(raw)
    dropped = rep["missing_collision_id"] + rep["duplicate_collision_id"] + rep["outside_period_or_no_date"]
    assert rep["rows_clean"] == rep["rows_raw"] - dropped == len(df)
    assert (~df["has_coords"]).sum() == rep["coords_missing"] + rep["coords_zero_or_outside_nyc"]


def test_zero_coordinates_become_missing(raw):
    r = raw.head(10).copy()
    r["latitude"], r["longitude"] = "0", "0"
    df, rep = clean(r)
    assert df["latitude"].isna().all() and rep["coords_zero_or_outside_nyc"] == 10


def test_duplicates_and_out_of_period_rows_are_dropped_and_counted(raw):
    r = pd.concat([raw.head(5), raw.head(2)])
    r.iloc[0, r.columns.get_loc("crash_date")] = "2019-05-01T00:00:00.000"
    df, rep = clean(r)
    assert rep["duplicate_collision_id"] == 2
    assert rep["outside_period_or_no_date"] == 1
    assert len(df) == 4


def test_injury_and_severe_definitions(raw):
    r = raw.head(4).copy()
    r["number_of_persons_injured"] = ["0", "1", str(C.SEVERE_MIN_INJURED), "0"]
    r["number_of_persons_killed"] = ["0", "0", "0", "1"]
    df, _ = clean(r)
    assert df["injury"].tolist() == [False, True, True, True]
    assert df["severe"].tolist() == [False, False, True, True]
