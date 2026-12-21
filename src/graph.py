"""Street network: streets are nodes, intersections with crashes are edges."""
from __future__ import annotations

import re

import networkx as nx
import numpy as np
import pandas as pd

from . import config as C

ABBREV = {
    "AVENUE": "AVE", "AV": "AVE", "STREET": "ST", "STR": "ST", "ROAD": "RD", "BOULEVARD": "BLVD",
    "PARKWAY": "PKWY", "EXPRESSWAY": "EXPY", "EXPWY": "EXPY", "PLACE": "PL", "DRIVE": "DR",
    "LANE": "LN", "TERRACE": "TER", "HIGHWAY": "HWY", "COURT": "CT", "TURNPIKE": "TPKE",
    "BRIDGE": "BR", "SQUARE": "SQ", "PLAZA": "PLZ", "CRESCENT": "CRES",
    "EAST": "E", "WEST": "W", "NORTH": "N", "SOUTH": "S", "SAINT": "ST",
}
FULL_NAME = {"AVE OF THE AMERICAS": "6 AVE", "AVE OF AMERICAS": "6 AVE"}
_ORDINAL = re.compile(r"\b(\d+)(ST|ND|RD|TH)\b")


def normalise_street(name) -> str | None:
    if name is None or pd.isna(name):
        return None
    s = re.sub(r"[^A-Z0-9 ]", " ", str(name).upper())
    s = _ORDINAL.sub(r"\1", s)
    toks = [ABBREV.get(t, t) for t in s.split()]
    s = " ".join(toks)
    s = FULL_NAME.get(s, s)
    return s or None


def build_graph(df: pd.DataFrame) -> nx.Graph:
    d = df.dropna(subset=["on_street", "cross_street", "borough_filled"])
    d = d[d["on_street"] != d["cross_street"]]
    a = d["on_street"] + " | " + d["borough_filled"]
    b = d["cross_street"] + " | " + d["borough_filled"]
    lo, hi = np.where(a < b, a, b), np.where(a < b, b, a)
    e = (pd.DataFrame({"u": lo, "v": hi, "injury": d["injury"].astype(int).to_numpy()})
         .groupby(["u", "v"], as_index=False).agg(crashes=("injury", "size"), injury_crashes=("injury", "sum")))
    G = nx.Graph()
    G.add_edges_from((r.u, r.v, {"crashes": r.crashes, "injury_crashes": r.injury_crashes})
                     for r in e.itertuples(index=False))
    return G


def centrality(G: nx.Graph, k: int = C.BETWEENNESS_SAMPLES, seed: int = C.SEED) -> pd.DataFrame:
    """Weighted degree and sampled betweenness on the largest component."""
    wdeg = dict(G.degree(weight="injury_crashes"))
    giant = G.subgraph(max(nx.connected_components(G), key=len)) if len(G) else G
    k = min(k, len(giant))
    btw = nx.betweenness_centrality(giant, k=k, seed=seed, normalized=True) if k else {}
    out = pd.DataFrame({"node": list(G.nodes())})
    out["street"] = out["node"].str.split(" | ", regex=False).str[0]
    out["borough"] = out["node"].str.split(" | ", regex=False).str[1]
    out["intersections"] = out["node"].map(dict(G.degree()))
    out["injury_crashes_at_intersections"] = out["node"].map(wdeg)
    out["betweenness"] = out["node"].map(btw).fillna(0.0)
    return out


def graph_summary(G: nx.Graph) -> dict:
    comps = sorted((len(c) for c in nx.connected_components(G)), reverse=True)
    return {"streets": G.number_of_nodes(), "intersections_with_crashes": G.number_of_edges(),
            "components": len(comps), "largest_component_share": comps[0] / max(1, G.number_of_nodes()) if comps else 0}
