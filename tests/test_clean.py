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
