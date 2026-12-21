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
