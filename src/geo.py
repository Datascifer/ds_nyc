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
    for lab in sorted(set(labels) - {-1}):
        m = pts[labels == lab]
        centre = (float(m["latitude"].mean()), float(m["longitude"].mean()))
        d = np.array([geodesic(centre, (a, b)).meters for a, b in zip(m["latitude"], m["longitude"])])
        rows.append({
            "cluster": int(lab), "place": _label(m),
            "borough": m["borough_filled"].mode().iloc[0] if m["borough_filled"].notna().any() else None,
            "injury_crashes": len(m), "persons_injured": int(m["persons_injured"].sum()),
            "lat": centre[0], "lon": centre[1],
            "median_radius_m": float(np.median(d)), "p90_radius_m": float(np.percentile(d, 90)),
        })
    cl = pd.DataFrame(rows)
    if cl.empty:
        return cl
    if len(cl) > 1:
        tree = BallTree(np.radians(cl[["lat", "lon"]].to_numpy()), metric="haversine")
        _, idx = tree.query(np.radians(cl[["lat", "lon"]].to_numpy()), k=2)
        nn = idx[:, 1]
        cl["nearest_cluster"] = cl["cluster"].to_numpy()[nn]
        cl["nearest_cluster_m"] = [geodesic((r.lat, r.lon), (cl.lat.iloc[j], cl.lon.iloc[j])).meters
                                   for r, j in zip(cl.itertuples(), nn)]
    else:
        cl["nearest_cluster"], cl["nearest_cluster_m"] = pd.NA, np.nan
    cl["diffuse"] = cl["p90_radius_m"] > C.DIFFUSE_FACTOR * eps_m
    cl["close_pair"] = cl["nearest_cluster_m"] < C.CLOSE_PAIR_FACTOR * eps_m
    return cl.sort_values("injury_crashes", ascending=False).reset_index(drop=True)
