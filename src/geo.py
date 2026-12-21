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
    out = df["borough"].copy()
    has_xy = df["latitude"].notna() & df["longitude"].notna()
    known = df[has_xy & df["borough"].notna()]
    todo = has_xy & df["borough"].isna()
    info = {"blank_borough": int(df["borough"].isna().sum()), "filled_from_coordinates": 0,
            "holdout_accuracy": None, "still_blank": int(df["borough"].isna().sum())}
    if len(known) < 50:
        return out, info
    X = np.radians(known[["latitude", "longitude"]].to_numpy())
    y = known["borough"].to_numpy()
    rng = np.random.default_rng(seed)
    test = rng.random(len(known)) < 0.10
    knn = KNeighborsClassifier(n_neighbors=5, metric="haversine", algorithm="ball_tree")
    knn.fit(X[~test], y[~test])
    info["holdout_accuracy"] = float((knn.predict(X[test]) == y[test]).mean()) if test.any() else None
    knn.fit(X, y)
    if todo.any():
        out.loc[todo] = knn.predict(np.radians(df.loc[todo, ["latitude", "longitude"]].to_numpy()))
    info["filled_from_coordinates"] = int(todo.sum())
    info["still_blank"] = int(out.isna().sum())
    return out, info


def find_clusters(pts: pd.DataFrame, eps_m: float = C.DBSCAN_EPS_M,
                  min_samples: int = C.DBSCAN_MIN_SAMPLES) -> np.ndarray:
    X = np.radians(pts[["latitude", "longitude"]].to_numpy())
    return DBSCAN(eps=eps_m / EARTH_M, min_samples=min_samples, metric="haversine",
                  algorithm="ball_tree").fit(X).labels_


def _label(group: pd.DataFrame) -> str:
    on = group["on_street"].dropna()
    cross = group["cross_street"].dropna()
    if on.empty:
        return "(no street name)"
    a = on.mode().iloc[0]
    b = cross[cross != a].mode()
    return f"{a} & {b.iloc[0]}" if len(b) else a


def check_clusters(pts: pd.DataFrame, labels: np.ndarray, eps_m: float = C.DBSCAN_EPS_M) -> pd.DataFrame:
    """One row per cluster with GeoPy distance checks."""
    rows = []
