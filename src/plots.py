"""Shared chart style and output writers."""
from __future__ import annotations

import json
import platform
from functools import lru_cache
from importlib.metadata import version, PackageNotFoundError

import matplotlib
import matplotlib.transforms
import matplotlib.pyplot as plt
import pandas as pd

from . import config as C

BLUE, ORANGE = "#0072B2", "#E69F00"  # Okabe-Ito
TEXT, TEXT2, GRID, CONTEXT = "#191919", "#666666", "#e6e6e6", "#c9c9c9"

PLAIN = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.10g}")


def style():
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 220, "font.size": 10,
        "axes.edgecolor": GRID, "axes.labelcolor": TEXT2, "axes.titlecolor": TEXT,
        "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
        "axes.axisbelow": True, "lines.linewidth": 2, "legend.frameon": False,
    })


@lru_cache(maxsize=1)
def provenance() -> dict:
    try:
        m = json.loads((C.DATA_RAW / "manifest.json").read_text())
    except FileNotFoundError:
        m = {}
    pkgs = {}
    for p in ("pandas", "numpy", "duckdb", "matplotlib", "nltk", "geopy", "networkx",
              "scikit-learn", "statsmodels"):
        try:
            pkgs[p] = version(p)
        except PackageNotFoundError:
            pkgs[p] = None
    return {"dataset": m.get("dataset", C.DATASET_ID), "pulled_at_utc": m.get("pulled_at_utc"),
            "rows_raw": m.get("rows"), "sha256": m.get("sha256"), "synthetic": m.get("synthetic", False),
            "period": f"{C.PERIOD_START} to {C.PERIOD_END}", "seed": C.SEED,
            "python": platform.python_version(), "packages": pkgs}
