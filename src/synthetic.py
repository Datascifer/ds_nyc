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
