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
