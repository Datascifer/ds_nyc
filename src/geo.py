"""Borough fill and injury hot spots (DBSCAN, checked with geodesic distance)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from geopy.distance import geodesic
from sklearn.cluster import DBSCAN
from sklearn.neighbors import BallTree, KNeighborsClassifier
