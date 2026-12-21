"""Map hand-typed vehicle types to a short list: aliases, keyword rules, edit distance."""
from __future__ import annotations

import re
from functools import lru_cache

import numpy as np
import pandas as pd
from nltk.metrics.distance import edit_distance
from nltk.tokenize import RegexpTokenizer

TOKENIZER = RegexpTokenizer(r"[a-z0-9]+")

NOT_RECORDED = "Not recorded"
OTHER = "Other / unclear"

TYPES = [
    "Sedan / car", "SUV / station wagon", "Taxi / limo", "Pick-up truck", "Van",
    "Truck (box, flat bed, other)", "Tractor-trailer", "Bus", "Emergency vehicle",
    "Heavy work vehicle", "Motorcycle", "Moped / motor scooter", "Bicycle", "E-bike",
    "E-scooter", OTHER, NOT_RECORDED,
]

ALIASES = {
    "pk": "Pick-up truck", "pick": "Pick-up truck", "pick up": "Pick-up truck",
    "subn": "SUV / station wagon", "suburban": "SUV / station wagon", "suv": "SUV / station wagon",
    "pas": "Sedan / car", "passenger": "Sedan / car", "4 dr sedan": "Sedan / car",
    "2 dr sedan": "Sedan / car", "3 door": "Sedan / car", "convertible": "Sedan / car",
    "com": "Truck (box, flat bed, other)", "commercial": "Truck (box, flat bed, other)",
    "rv": OTHER, "c1": OTHER, "flat rack": "Tractor-trailer", "chassis cab": "Truck (box, flat bed, other)",
    "scooter": "Moped / motor scooter",
    "unk": NOT_RECORDED, "unknown": NOT_RECORDED, "unkn": NOT_RECORDED, "na": NOT_RECORDED,
}

RULES: list[tuple[str, tuple[str, ...]]] = [
    ("E-bike", ("ebike",)),
    ("E-scooter", ("escooter", "standing")),
    ("Emergency vehicle", ("ambulance", "ambu", "amb", "ems", "fdny", "firetruck", "fire", "police", "nypd")),
    ("Bus", ("bus", "omnibus")),
    ("Taxi / limo", ("taxi", "cab", "limo", "limousine", "livery")),
    ("Heavy work vehicle", ("garbage", "refuse", "sanitation", "dump", "concrete", "mixer", "tow",
                            "wrecker", "plow", "sweep", "sweeper", "boom", "forklift", "armored",
                            "pallet", "crane", "backhoe", "bulldozer")),
    ("Tractor-trailer", ("tractor", "trailer", "tanker", "semi", "multi", "wheeled")),
    ("Pick-up truck", ("pickup", "pick")),
    ("Motorcycle", ("motorcycle", "motorbike", "dirt", "minibike", "minicycle")),
    ("Moped / motor scooter", ("moped", "motorscooter", "scooter", "vespa")),
    ("Bicycle", ("bike", "bicycle", "pedicab", "cycle")),
    ("Van", ("van", "minivan", "camper")),
    ("Truck (box, flat bed, other)", ("truck", "box", "flat", "bed", "chassis", "stake", "beverage",
                                      "carry", "refrigerated", "body", "usps", "ups", "fedex",
                                      "delivery", "lunch", "f550", "f350", "commercial")),
    ("SUV / station wagon", ("suv", "sport", "utility", "wagon", "station")),
    ("Sedan / car", ("sedan", "car", "coupe", "hatchback", "convertible", "door", "passenger")),
]

_JOIN = [(re.compile(r"\be[\s\-]*bike"), "ebike"), (re.compile(r"\be[\s\-]*scoo\w*"), "escooter"),
         (re.compile(r"\bmotor\s+scoo\w*"), "motorscooter"), (re.compile(r"\bfire\s*tr\w*"), "firetruck"),
         (re.compile(r"\bpick[\s\-]*up\b"), "pickup"), (re.compile(r"\bmotor\s*cycle"), "motorcycle"),
         (re.compile(r"\bsport\s+utility"), "suv")]


def normalise(raw) -> str:
    if raw is None or (isinstance(raw, float) and np.isnan(raw)) or pd.isna(raw):
        return ""
    s = str(raw).lower().strip()
    for pat, rep in _JOIN:
        s = pat.sub(rep, s)
    return " ".join(TOKENIZER.tokenize(s))


EXACT_ONLY = {"ebike", "escooter", "amb", "ems", "cab", "bus", "van", "car", "box", "bed", "body",
              "semi", "multi", "fdny", "ups", "suv"}


def _token_matches(tok: str, kw: str) -> bool:
    if tok == kw:
        return True
    if kw in EXACT_ONLY:
        return False
    if len(tok) >= 4 and kw.startswith(tok):          # truncated at 10 characters
        return True
    if len(tok) >= 5 and len(kw) >= 5:                 # misspelling
        limit = 1 if len(kw) < 8 else 2
        return abs(len(tok) - len(kw)) <= limit and edit_distance(tok, kw) <= limit
    return False


@lru_cache(maxsize=None)
def classify(raw) -> str:
    s = normalise(raw)
    if not s:
        return NOT_RECORDED
    if s in ALIASES:
        return ALIASES[s]
    toks = s.split()
    for label, kws in RULES:
        if any(_token_matches(t, k) for t in toks for k in kws):
            return label
    return OTHER


def classify_series(s: pd.Series) -> pd.Series:
    """Classify each distinct spelling once, then map back (about 800 distinct values)."""
    uniq = pd.unique(s.astype("object"))
    lookup = {u: classify(u if not pd.isna(u) else None) for u in uniq}
    return s.astype("object").map(lookup)


def spelling_groups(raws: pd.Series, max_distance: int = 2) -> pd.DataFrame:
    """Group leftover spellings by edit distance (single-link) for review."""
    vals = sorted({normalise(r) for r in raws if normalise(r)})
    parent = list(range(len(vals)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(vals)):
        for j in range(i + 1, len(vals)):
            if abs(len(vals[i]) - len(vals[j])) <= max_distance and edit_distance(vals[i], vals[j]) <= max_distance:
                parent[find(i)] = find(j)
    groups = pd.DataFrame({"spelling": vals, "group": [find(i) for i in range(len(vals))]})
    groups["group_size"] = groups.groupby("group")["spelling"].transform("size")
    return groups.sort_values(["group_size", "group", "spelling"], ascending=[False, True, True])


def make_label_sample(raw: pd.Series, n: int = 200, seed: int = 0) -> pd.DataFrame:
    """Half the most common spellings, half random from the rest; no model guess shown."""
    counts = raw.fillna("").astype(str).str.strip().replace("", "(blank)").value_counts()
    top = counts.head(n // 2)
    rest = counts.iloc[n // 2:]
    rng = np.random.default_rng(seed)
    pick = rest.iloc[rng.choice(len(rest), size=min(n - len(top), len(rest)), replace=False)] if len(rest) else rest
    out = pd.concat([top.rename("rows").to_frame().assign(stratum="top"),
                     pick.rename("rows").to_frame().assign(stratum="random")])
    out.index.name = "raw"
    out = out.reset_index()
    out["hand_label"] = ""
    out["note"] = ""
    return out.sample(frac=1, random_state=seed).reset_index(drop=True)  # shuffle: no frequency cue


def accuracy(labels: pd.DataFrame) -> dict:
    """Spelling- and row-weighted accuracy against hand labels."""
    lab = labels[labels["hand_label"].fillna("").str.strip() != ""].copy()
    if lab.empty:
        return {"n_labelled": 0}
    bad = set(lab["hand_label"]) - set(TYPES)
    if bad:
        raise ValueError(f"hand_label values not in TYPES: {sorted(bad)}")
    lab["predicted"] = lab["raw"].map(lambda r: classify(None if r == "(blank)" else r))
    lab["correct"] = lab["predicted"] == lab["hand_label"]
    k, n = int(lab["correct"].sum()), len(lab)
    z = 1.96
    p = k / n
    den = 1 + z**2 / n
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    centre = (p + z**2 / (2 * n)) / den
    return {
        "n_labelled": n,
        "spelling_accuracy": p,
        "spelling_accuracy_95ci": (centre - half, centre + half),
        "row_weighted_accuracy": float((lab["correct"] * lab["rows"]).sum() / lab["rows"].sum()),
        "by_stratum": lab.groupby("stratum")["correct"].mean().to_dict(),
        "errors": lab.loc[~lab["correct"], ["raw", "rows", "hand_label", "predicted"]]
                     .sort_values("rows", ascending=False).to_dict("records"),
    }
