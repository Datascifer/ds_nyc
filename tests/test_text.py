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


def test_normalise_joins_split_prefixes():
    assert normalise("E - Bike") == "ebike"
    assert normalise("Pick-up Truck") == "pickup truck"


def test_label_sample_is_stratified_and_blind():
    raw = pd.Series(["Sedan"] * 50 + ["Bike"] * 20 + [f"odd{i}" for i in range(400)])
    s = make_label_sample(raw, n=200, seed=1)
    assert len(s) == 200 and s["raw"].is_unique
    assert set(s["stratum"]) == {"top", "random"} and (s["stratum"] == "top").sum() == 100
    assert "predicted" not in s.columns  # the labeller must not see the model's guess
    assert (s["hand_label"] == "").all()


def test_accuracy_counts_rows_and_spellings():
    lab = pd.DataFrame({"raw": ["Sedan", "Bike", "GOLF CART"], "rows": [90, 9, 1],
                        "stratum": ["top", "top", "random"],
                        "hand_label": ["Sedan / car", "Bicycle", "Heavy work vehicle"]})
    a = accuracy(lab)
    assert a["n_labelled"] == 3
    assert a["spelling_accuracy"] == pytest.approx(2 / 3)
    assert a["row_weighted_accuracy"] == pytest.approx(0.99)
    assert a["errors"][0]["raw"] == "GOLF CART"


def test_accuracy_rejects_labels_outside_the_list():
    lab = pd.DataFrame({"raw": ["Sedan"], "rows": [1], "stratum": ["top"], "hand_label": ["Car"]})
    with pytest.raises(ValueError):
        accuracy(lab)
