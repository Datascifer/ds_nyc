"""Settings and thresholds."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
SQL_DIR = ROOT / "sql"
FIGURES = ROOT / "reports" / "figures"
TABLES = ROOT / "reports" / "tables"
LABELS = ROOT / "labels"

DATASET_ID = "h9gi-nx95"
DATASET_NAME = "Motor Vehicle Collisions - Crashes"
API_URL = f"https://data.cityofnewyork.us/resource/{DATASET_ID}.csv"
PERIOD_START = "2023-01-01"
PERIOD_END = "2025-12-31"
TRAIN_YEARS = (2023, 2024)
TEST_YEAR = 2025

SEED = 20231101

SEVERE_MIN_INJURED = 3

MIN_CRASHES_CORRIDOR = 300    # 3 years; keeps the 95% interval on injury share within about +/-6 points
MIN_CRASHES_GROUP = 300       # any other group shown in a ranked chart (vehicle type, etc.)

DBSCAN_EPS_M = 40             # two crashes within 40 m count as neighbours
DBSCAN_MIN_SAMPLES = 30       # injury crashes needed to seed a cluster over 3 years
DIFFUSE_FACTOR = 3.0          # flag a cluster whose 90th-percentile radius exceeds 3 x eps
CLOSE_PAIR_FACTOR = 2.0       # flag two clusters whose centres are closer than 2 x eps

LABEL_SAMPLE_SIZE = 200       # hand-checked vehicle-type strings (100 most common + 100 random)

BETWEENNESS_SAMPLES = 500     # k for sampled betweenness (exact is O(VE))

LAT_MIN, LAT_MAX, LON_MIN, LON_MAX = 40.49, 40.92, -74.27, -73.68

