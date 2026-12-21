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


def save_figure(fig, name: str):
    p = provenance()
    pulled = (p["pulled_at_utc"] or "unknown")[:10]
    fig.tight_layout()
    below = fig.transFigure + matplotlib.transforms.ScaledTranslation(0, -14 / 72, fig.dpi_scale_trans)
    fig.text(0.01, 0, f"Source: NYC Open Data, {C.DATASET_NAME} ({C.DATASET_ID}), "
             f"crashes {C.PERIOD_START[:4]}-{C.PERIOD_END[:4]}, pulled {pulled}.",
             fontsize=7.5, color=TEXT2, ha="left", va="top", transform=below)
    if p["synthetic"]:
        fig.text(0.5, 0.5, "SYNTHETIC TEST DATA", ha="center", va="center", rotation=22,
                 fontsize=40, color="#d0d0d0", alpha=0.6, zorder=100)
    C.FIGURES.mkdir(parents=True, exist_ok=True)
    path = C.FIGURES / f"{name}.png"
    fig.savefig(path, bbox_inches="tight", facecolor="white",
                metadata={"Source": C.API_URL, "Description": json.dumps(p)})
    return path


def save_table(df: pd.DataFrame, name: str):
    C.TABLES.mkdir(parents=True, exist_ok=True)
    path = C.TABLES / f"{name}.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("# provenance: " + json.dumps(provenance()) + "\n")
        df.to_csv(f, index=False)
    return path


def dot_interval(ax, labels, est, lo, hi, ref=None, ref_label=None, ns=None):
    """Horizontal dot-and-interval chart, sorted as given (bottom to top)."""
    import numpy as np
    y = np.arange(len(labels))
    ax.hlines(y, lo, hi, color=BLUE, lw=2)
    ax.plot(est, y, "o", color=BLUE, ms=7, mec="white", mew=1.5)
    if ref is not None:
        ax.axvline(ref, color=TEXT2, ls="--", lw=1)
        if ref_label:
            ax.text(ref, -0.55, f" {ref_label}", color=TEXT2, fontsize=8, va="bottom", ha="left")
    tick = [f"{l}  (n={n:,})" for l, n in zip(labels, ns)] if ns is not None else list(labels)
    ax.set_yticks(y, tick)
    ax.grid(axis="y", visible=False)
    ax.set_ylim(-0.6, len(labels) - 0.2)
    return ax
