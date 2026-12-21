import pandas as pd
import pytest

from src.text import NOT_RECORDED, OTHER, TYPES, accuracy, classify, make_label_sample, normalise

CASES = [
    ("Sedan", "Sedan / car"), ("4 dr sedan", "Sedan / car"), ("PAS", "Sedan / car"),
    ("Station Wagon/Sport Utility Vehicle", "SUV / station wagon"), ("subn", "SUV / station wagon"),
    ("Taxi", "Taxi / limo"), ("LIMO", "Taxi / limo"),
    ("Pick-up Truck", "Pick-up truck"), ("PK", "Pick-up truck"), ("PICK UP", "Pick-up truck"),
    ("Box Truck", "Truck (box, flat bed, other)"), ("Chassis Cab", "Truck (box, flat bed, other)"),
    ("Lunch Wagon", "Truck (box, flat bed, other)"), ("Stake or Rack", "Truck (box, flat bed, other)"),
    ("Tractor Truck Diesel", "Tractor-trailer"), ("Flat Rack", "Tractor-trailer"),
    ("Bus", "Bus"), ("School Bus", "Bus"), ("MTA BUS", "Bus"),
    ("Ambulance", "Emergency vehicle"), ("AMBULENCE", "Emergency vehicle"), ("FDNY AMBUL", "Emergency vehicle"),
    ("FIRETRUCK", "Emergency vehicle"), ("FDNY TRUCK", "Emergency vehicle"),
    ("Garbage or Refuse", "Heavy work vehicle"), ("GARBAGE TR", "Heavy work vehicle"),
    ("Tow Truck / Wrecker", "Heavy work vehicle"), ("Dump", "Heavy work vehicle"),
    ("Motorcycle", "Motorcycle"), ("motorcyle", "Motorcycle"), ("Dirt Bike", "Motorcycle"),
    ("Moped", "Moped / motor scooter"), ("MOTOR SCOO", "Moped / motor scooter"), ("Scooter", "Moped / motor scooter"),
    ("Bike", "Bicycle"), ("Pedicab", "Bicycle"),
    ("E-Bike", "E-bike"), ("e bike", "E-bike"),
    ("E-Scooter", "E-scooter"), ("Standing Scooter", "E-scooter"),
    ("Van", "Van"), ("Refrigerated Van", "Van"),
    ("GOLF CART", OTHER), ("UNK", NOT_RECORDED), (None, NOT_RECORDED), ("", NOT_RECORDED), ("   ", NOT_RECORDED),
]


@pytest.mark.parametrize("raw,expected", CASES)
def test_known_spellings(raw, expected):
    assert classify(raw) == expected


def test_outputs_are_always_from_the_short_list():
    for raw, _ in CASES:
        assert classify(raw) in TYPES
