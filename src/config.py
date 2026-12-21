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

