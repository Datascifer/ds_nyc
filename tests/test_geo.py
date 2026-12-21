import numpy as np
import pandas as pd
import pytest
from geopy.distance import geodesic

from src import config as C
from src.geo import check_clusters, fill_borough, find_clusters


def _blob(lat, lon, n, sd_m, rng, street=("A ST", "B AVE")):
    dlat = sd_m / 111_000
    dlon = sd_m / (111_000 * np.cos(np.radians(lat)))
    return pd.DataFrame({"latitude": lat + rng.normal(0, dlat, n), "longitude": lon + rng.normal(0, dlon, n),
                         "persons_injured": 1, "on_street": street[0], "cross_street": street[1],
                         "borough_filled": "BROOKLYN"})


def test_geodesic_sanity():
    assert geodesic((40.70, -73.95), (40.71, -73.95)).meters == pytest.approx(1110, rel=0.01)


