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


def _get(session, params: dict, retries: int = 5):
    for attempt in range(retries):
        try:
            r = session.get(C.API_URL, params=params, timeout=120)
            if r.status_code == 200:
                return r
            if r.status_code in (429, 500, 502, 503, 504):
                raise RuntimeError(f"HTTP {r.status_code}")
            r.raise_for_status()
        except Exception as e:  # network errors and retryable statuses
            if attempt == retries - 1:
                raise
            wait = 2 ** attempt
            print(f"  retry {attempt + 1}/{retries - 1} in {wait}s ({e})", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError("unreachable")


def expected_rows(session, start: str, end: str) -> int:
    r = _get(session, {"$select": "count(*) AS n", "$where": _where(start, end)})
    return int(r.text.splitlines()[1].strip('"'))


def download(start: str, end: str, out_dir: Path = C.DATA_RAW) -> Path:
    import requests

    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"crashes_{start}_{end}.csv"
    s = requests.Session()
    if token := os.environ.get("SODA_APP_TOKEN"):
        s.headers["X-App-Token"] = token
    n_expected = expected_rows(s, start, end)
    print(f"{n_expected:,} rows expected for {start} to {end}")
    offset, n_rows = 0, 0
    tmp = out.with_suffix(".part")
