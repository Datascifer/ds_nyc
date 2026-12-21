"""Borough fill and injury hot spots (DBSCAN, checked with geodesic distance)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from geopy.distance import geodesic
from sklearn.cluster import DBSCAN
from sklearn.neighbors import BallTree, KNeighborsClassifier

from . import config as C

EARTH_M = 6_371_008.8


def valid_coords(lat: pd.Series, lon: pd.Series) -> pd.Series:
    return lat.between(C.LAT_MIN, C.LAT_MAX) & lon.between(C.LON_MIN, C.LON_MAX)


def fill_borough(df: pd.DataFrame, seed: int = C.SEED) -> tuple[pd.Series, dict]:
    """Fill blank boroughs from the 5 nearest crashes; accuracy from a 10% hold-out."""
