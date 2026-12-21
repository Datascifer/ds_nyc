import numpy as np
import pandas as pd
import pytest
from geopy.distance import geodesic

from src import config as C
from src.geo import check_clusters, fill_borough, find_clusters


def _blob(lat, lon, n, sd_m, rng, street=("A ST", "B AVE")):
    dlat = sd_m / 111_000
    dlon = sd_m / (111_000 * np.cos(np.radians(lat)))
