import pandas as pd

from src import config as C
from src.models import calibration_table, daily_frame


def test_daily_frame_has_every_day_and_flags_holidays():
    d = daily_frame(pd.DataFrame({"day": ["2023-01-02"], "crashes": [5], "injury_crashes": [2]}))
    assert len(d) == len(pd.date_range(C.PERIOD_START, C.PERIOD_END))
    assert d.loc[d["day"] == "2023-01-03", "crashes"].item() == 0           # missing day -> 0, not dropped
    assert d.loc[d["day"] == "2023-07-04", "holiday"].item() == 1


def test_calibration_table_bins():
    t = calibration_table([0, 1] * 50, [i / 100 for i in range(100)], bins=5)
    assert len(t) == 5 and t["n"].sum() == 100
