"""Fake crashes with the real schema, for tests and offline runs."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config as C

VEHICLES = [
    ("Sedan", 450), ("Station Wagon/Sport Utility Vehicle", 340), ("Taxi", 28), ("Pick-up Truck", 24),
    ("Bike", 20), ("Bus", 19), ("Box Truck", 15), ("Motorcycle", 11), ("Moped", 8), ("E-Bike", 8),
    ("Tractor Truck Diesel", 7), ("Van", 6), ("Ambulance", 6), ("E-Scooter", 5), ("Dump", 3),
    ("Convertible", 3), ("PK", 3), ("Garbage or Refuse", 2), ("Flat Bed", 2), ("Standing Scooter", 1.4),
    ("Tow Truck / Wrecker", 1.2), ("AMBULANCE", 1), ("subn", .6), ("LIMO", .6), ("4 dr sedan", .3),
    ("FIRE TRUCK", .2), ("School Bus", .2), ("FDNY AMBUL", .1), ("GARBAGE TR", .1), ("MOTOR SCOO", .05),
    ("AMBULENCE", .03), ("motorcyle", .03), ("UNK", .05), ("GOLF CART", .04), ("c1", .04),
]
FACTORS = [("Driver Inattention/Distraction", 25), ("Unspecified", 24), ("Failure to Yield Right-of-Way", 8),
           ("Following Too Closely", 7), ("Passing or Lane Usage Improper", 5), ("Unsafe Speed", 4),
           ("Backing Unsafely", 3), ("Traffic Control Disregarded", 3), ("Other Vehicular", 3),
           ("Driver Inexperience", 2), ("Turning Improperly", 2), ("Alcohol Involvement", 1)]
RISK = {"Bike": 2.2, "E-Bike": 2.3, "Moped": 1.9, "Motorcycle": 2.4, "E-Scooter": 2.1,
        "Standing Scooter": 1.9, "Bus": 0.4, "Ambulance": 0.3, "Taxi": 0.2}
CENTRES = {"BROOKLYN": (40.655, -73.945), "QUEENS": (40.715, -73.83), "BRONX": (40.84, -73.885),
           "MANHATTAN": (40.775, -73.97), "STATEN ISLAND": (40.59, -74.13)}
BORO_W = {"BROOKLYN": .33, "QUEENS": .28, "BRONX": .17, "MANHATTAN": .16, "STATEN ISLAND": .06}


def _street_variants(kind: str, n: int, rng) -> str:
    if kind == "ave":
        return rng.choice([f"{n} AVENUE", f"{n} AVE", f"{n}TH AVENUE" if n > 3 else f"{n} AVENUE"])
    return rng.choice([f"EAST {n} STREET", f"E {n} ST", f"EAST {n}TH STREET" if n > 3 else f"EAST {n} STREET"])


def make_crashes(n: int = 80_000, start: str = C.PERIOD_START, end: str = C.PERIOD_END,
                 seed: int = C.SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    days = pd.date_range(start, end, freq="D")
    w = (1 + 0.12 * np.sin(2 * np.pi * (days.dayofyear.to_numpy() - 100) / 365)) * np.where(days.dayofweek >= 5, 0.85, 1.05)
    w = np.asarray(w) * np.where(days.year == 2025, 0.94, 1.0)
    date = days[rng.choice(len(days), n, p=w / w.sum())]
    hour_w = np.array([3, 2, 1.6, 1.4, 1.5, 2, 3.5, 5, 6, 5.5, 5.5, 6, 6.3, 6.5, 7.5, 8, 8.5, 8.3, 7, 6, 5, 4.5, 4, 3.5])
    hour = rng.choice(24, n, p=hour_w / hour_w.sum())
    minute = rng.integers(0, 60, n)

    boros = np.array(list(BORO_W))
    boro = rng.choice(boros, n, p=list(BORO_W.values()))
    ai = np.minimum(rng.zipf(1.6, n) - 1, 11)
    si = rng.integers(0, 60, n)
    hot = rng.random(n) < 0.25
    si[hot] = rng.choice([7, 23, 41], hot.sum())
    lat = np.array([CENTRES[b][0] for b in boro]) + (si - 30) * 0.00072
    lon = np.array([CENTRES[b][1] for b in boro]) + (ai - 6) * 0.0029
    lat += rng.normal(0, 0.00012, n)
    lon += rng.normal(0, 0.00015, n)
    on = np.array([_street_variants("ave", a + 1, rng) for a in ai], dtype=object)
    cross = np.array([_street_variants("st", s + 1, rng) for s in si], dtype=object)
    off = np.full(n, None, dtype=object)
    kind = rng.random(n)
    cross[kind > 0.53] = None
    midblock = kind > 0.80
    off[midblock] = [f"{rng.integers(1, 999)} {o}" for o in on[midblock]]
    on[midblock] = None
    lat[midblock] += rng.normal(0, 0.0003, midblock.sum())

    v_names = np.array([v for v, _ in VEHICLES], dtype=object)
    v_w = np.array([x for _, x in VEHICLES], float)
    v1 = rng.choice(v_names, n, p=v_w / v_w.sum())
    v1[rng.random(n) < 0.017] = None
    v2 = rng.choice(v_names, n, p=v_w / v_w.sum())
    v2[rng.random(n) < 0.25] = None

    logit = -0.55 + 0.25 * np.isin(hour, [0, 1, 2, 3, 4, 22, 23]) + np.array([RISK.get(v, 0) for v in v1]) \
        + 0.12 * (boro == "BRONX") - 0.15 * (boro == "STATEN ISLAND") + 0.05 * np.isin(date.month, [6, 7, 8])
    injured = np.where(rng.random(n) < 1 / (1 + np.exp(-logit)), rng.choice([1, 1, 1, 2, 2, 3, 4], n), 0)
    killed = ((injured > 0) & (rng.random(n) < 0.006)).astype(int)
    ped = np.where(injured > 0, rng.binomial(injured, 0.25), 0)
    cyc = np.where(np.isin(v1, ["Bike", "E-Bike"]), np.minimum(injured, 1), 0)
    mot = np.maximum(injured - ped - cyc, 0)

    f_names = np.array([f for f, _ in FACTORS], dtype=object)
    f_w = np.array([x for _, x in FACTORS], float)

    boro_out = boro.astype(object)
    boro_out[rng.random(n) < 0.23] = None
    lat_out, lon_out = lat.round(6).astype(object), lon.round(6).astype(object)
    gone = rng.random(n) < 0.055
    lat_out[gone], lon_out[gone] = None, None
    zero = (~gone) & (rng.random(n) < 0.01)
    lat_out[zero], lon_out[zero] = 0.0, 0.0

    df = pd.DataFrame({
        "collision_id": [f"{x:032x}" for x in rng.integers(0, 2**63, n, dtype=np.int64)],
        "crash_date": pd.DatetimeIndex(date).strftime("%Y-%m-%dT00:00:00.000"),
        "crash_time": [f"{h}:{m:02d}" for h, m in zip(hour, minute)],
        "borough": boro_out, "zip_code": None, "latitude": lat_out, "longitude": lon_out,
        "on_street_name": on, "cross_street_name": cross, "off_street_name": off,
        "number_of_persons_injured": injured, "number_of_persons_killed": killed,
        "number_of_pedestrians_injured": ped, "number_of_pedestrians_killed": 0,
        "number_of_cyclist_injured": cyc, "number_of_cyclist_killed": 0,
        "number_of_motorist_injured": mot, "number_of_motorist_killed": killed,
        "contributing_factor_vehicle_1": rng.choice(f_names, n, p=f_w / f_w.sum()),
        "contributing_factor_vehicle_2": np.where(v2 == None, None, "Unspecified"),  # noqa: E711
        "contributing_factor_vehicle_3": None, "contributing_factor_vehicle_4": None,
        "contributing_factor_vehicle_5": None,
        "vehicle_type_code1": v1, "vehicle_type_code2": v2, "vehicle_type_code_3": None,
        "vehicle_type_code_4": None, "vehicle_type_code_5": None,
    })
    return df[C.API_FIELDS]
