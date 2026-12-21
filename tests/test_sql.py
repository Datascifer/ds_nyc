"""Metric queries checked against a table small enough to compute by hand."""
import pandas as pd
import pytest

from src import config as C
from src.metrics import connect, run_sql, sql_text, wilson


@pytest.fixture
def con():
    rows = [
        ("a", "BRONX", 0, 0, "1 AVE", "E 1 ST", "Sedan / car"),
        ("b", "BRONX", 1, 0, "1 AVE", "E 2 ST", "Sedan / car"),
        ("c", "BRONX", 0, 1, "E 2 ST", "1 AVE", "Bicycle"),
        ("d", "QUEENS", None, 0, "1 AVE", None, "Sedan / car"),
        ("e", None, 3, 0, None, None, "Sedan / car"),
    ]
    df = pd.DataFrame(rows, columns=["collision_id", "borough_filled", "number_of_persons_injured",
                                     "number_of_persons_killed", "on_street", "cross_street", "vehicle_group_1"])
    df["number_of_persons_injured"] = df["number_of_persons_injured"].astype("Int64")
    df["year"] = 2024
    return connect(df=df)


def test_injury_share_by_borough(con):
    r = run_sql(con, "injury_share_by_borough").set_index("borough")
    assert r.loc["BRONX", "crashes"] == 3 and r.loc["BRONX", "injury_crashes"] == 2
    assert r.loc["BRONX", "injury_per_1000"] == pytest.approx(666.7)
    assert r.loc["QUEENS", "injury_crashes"] == 0      # NULL injured count is not an injury
    assert r.loc["Not known", "crashes"] == 1           # blank borough is shown, not dropped


def test_severe_threshold_is_a_parameter(con):
    r = run_sql(con, "severe_crash_count", severe_min_injured=3)
    assert int(r["severe_crashes"].iloc[0]) == 2 and int(r["fatal_crashes"].iloc[0]) == 1
    r = run_sql(con, "severe_crash_count", severe_min_injured=4)
    assert int(r["severe_crashes"].iloc[0]) == 1


def test_corridor_counts_on_or_cross_once_and_applies_minimum(con):
    r = run_sql(con, "corridor_injury_share", min_crashes=1).set_index(["street", "borough"])
    assert r.loc[("1 AVE", "BRONX"), "crashes"] == 3     # on-street twice, cross-street once
    assert r.loc[("E 2 ST", "BRONX"), "crashes"] == 2
    r = run_sql(con, "corridor_injury_share", min_crashes=3)
    assert list(zip(r["street"], r["borough"])) == [("1 AVE", "BRONX")]


def test_small_vehicle_groups_fold_into_other(con):
    r = run_sql(con, "injury_share_by_vehicle", min_crashes=2).set_index("vehicle_group")
    assert "Bicycle" not in r.index and r.loc["Other / unclear", "crashes"] == 1


def test_every_metric_uses_the_same_injury_definition():
    rule = "COALESCE(number_of_persons_injured, 0)"
    for name in ("injury_share_by_borough", "injury_share_by_hour", "injury_share_by_weekday",
                 "injury_share_by_month", "corridor_injury_share", "injury_share_by_vehicle", "daily_crashes"):
        assert rule in sql_text(name), name


def test_sql_matches_the_cleaned_flag(cleaned):
    df, _ = cleaned
    r = run_sql(connect(df=df), "injury_share_by_borough")
    assert r["injury_crashes"].sum() == df["injury"].sum()
    assert r["crashes"].sum() == len(df)


def test_wilson_interval():
    p, lo, hi = wilson(50, 100)
    assert p == 0.5 and lo == pytest.approx(0.4038, abs=1e-3) and hi == pytest.approx(0.5962, abs=1e-3)
