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
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        while True:
            params = {"$select": ",".join(C.API_FIELDS), "$where": _where(start, end),
                      "$order": "collision_id", "$limit": PAGE, "$offset": offset}
            text = _get(s, params).text
            header, _, body = text.partition("\n")
            n_page = sum(1 for _ in csv.reader(io.StringIO(body)))  # records, not lines
            if offset == 0:
                f.write(header + "\n")
            f.write(body if body.endswith("\n") or not body else body + "\n")
            n_rows += n_page
            print(f"  {n_rows:,} / {n_expected:,}")
            if n_page < PAGE:
                break
            offset += PAGE
    with open(tmp, encoding="utf-8", newline="") as f:
        n_records = sum(1 for _ in csv.reader(f)) - 1
    if n_records != n_expected:
        raise RuntimeError(f"downloaded {n_records:,} records but the API reported {n_expected:,}; "
                           "the dataset may have been updated mid-download, so run again")
    tmp.replace(out)
    write_manifest(out, start, end, n_records, synthetic=False)
    return out


def write_manifest(path: Path, start: str, end: str, rows: int, synthetic: bool) -> dict:
    m = {
        "dataset": f"{C.DATASET_NAME} ({C.DATASET_ID})",
        "url": C.API_URL,
        "where": _where(start, end),
        "file": path.name,
        "pulled_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rows": rows,
        "bytes": path.stat().st_size,
        "sha256": sha256(path),
        "synthetic": synthetic,
    }
    (path.parent / "manifest.json").write_text(json.dumps(m, indent=2))
    print(json.dumps(m, indent=2))
    return m


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", default=C.PERIOD_START)
    ap.add_argument("--end", default=C.PERIOD_END)
    ap.add_argument("--synthetic", action="store_true", help="write fake data with the real schema instead")
    ap.add_argument("--rows", type=int, default=80_000, help="rows of synthetic data")
    a = ap.parse_args(argv)
    if a.synthetic:
        from .synthetic import make_crashes
        C.DATA_RAW.mkdir(parents=True, exist_ok=True)
        out = C.DATA_RAW / f"crashes_{a.start}_{a.end}.csv"
        df = make_crashes(a.rows, a.start, a.end)
        df.to_csv(out, index=False)
        write_manifest(out, a.start, a.end, len(df), synthetic=True)
    else:
        download(a.start, a.end)


if __name__ == "__main__":
    main()
