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

