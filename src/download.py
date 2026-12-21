"""Download one period of the crashes dataset from the NYC Open Data (Socrata) API."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from . import config as C

PAGE = 50_000


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _where(start: str, end: str) -> str:
    return f"crash_date between '{start}T00:00:00' and '{end}T23:59:59'"


