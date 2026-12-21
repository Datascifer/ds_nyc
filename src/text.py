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
