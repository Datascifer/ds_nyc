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


def test_planted_clusters_are_found_and_checked():
    rng = np.random.default_rng(0)
    pts = pd.concat([_blob(40.70, -73.95, 60, 8, rng), _blob(40.72, -73.95, 60, 8, rng, ("C ST", "D AVE")),
                     _blob(40.71, -73.90, 5, 500, rng)], ignore_index=True)
    labels = find_clusters(pts)
    cl = check_clusters(pts, labels)
    assert len(cl) == 2
    assert (cl["p90_radius_m"] < 30).all() and not cl["diffuse"].any()
    assert cl["nearest_cluster_m"].iloc[0] == pytest.approx(2220, rel=0.02)
    assert set(cl["place"]) == {"A ST & B AVE", "C ST & D AVE"}


def test_diffuse_flag_for_chained_cluster():
    rng = np.random.default_rng(1)
    lats = np.linspace(40.70, 40.71, 1000)  # a 1.1 km line of crashes 1.1 m apart: DBSCAN chains it
    pts = pd.DataFrame({"latitude": lats, "longitude": -73.95 + rng.normal(0, 1e-5, 1000), "persons_injured": 1,
                        "on_street": "LONG AVE", "cross_street": None, "borough_filled": "QUEENS"})
    cl = check_clusters(pts, find_clusters(pts))
    assert len(cl) == 1 and bool(cl["diffuse"].iloc[0])


def test_fill_borough_from_neighbours():
    rng = np.random.default_rng(2)
    a = _blob(40.65, -73.95, 100, 200, rng).assign(borough="BROOKLYN")
    b = _blob(40.85, -73.88, 100, 200, rng).assign(borough="BRONX")
    df = pd.concat([a, b], ignore_index=True)
    df.loc[[0, 150], "borough"] = None
    df.loc[5, ["latitude", "longitude"]] = np.nan
    df.loc[5, "borough"] = None
    filled, info = fill_borough(df)
    assert filled[0] == "BROOKLYN" and filled[150] == "BRONX" and pd.isna(filled[5])
    assert info["filled_from_coordinates"] == 2 and info["still_blank"] == 1
