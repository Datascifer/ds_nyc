import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.synthetic import make_crashes  # noqa: E402
from src.clean import clean  # noqa: E402


@pytest.fixture(scope="session")
def raw():
    return make_crashes(4000, seed=7)


@pytest.fixture(scope="session")
def cleaned(raw):
    df, rep = clean(raw.copy())
    return df, rep
