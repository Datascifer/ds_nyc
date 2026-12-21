import pandas as pd
import pytest

from src.graph import build_graph, centrality, normalise_street


@pytest.mark.parametrize("raw,expected", [
    ("WEST 57 STREET", "W 57 ST"), ("West 57th Street", "W 57 ST"), ("W. 57 ST", "W 57 ST"),
    ("AVENUE OF THE AMERICAS", "6 AVE"), ("ATLANTIC AVENUE", "ATLANTIC AVE"),
    ("BROOKLYN QUEENS EXPRESSWAY", "BROOKLYN QUEENS EXPY"), ("  grand   concourse ", "GRAND CONCOURSE"),
    (None, None), ("", None),
])
def test_normalise_street(raw, expected):
    assert normalise_street(raw) == expected


def _rows(rows):
    return pd.DataFrame(rows, columns=["on_street", "cross_street", "borough_filled", "injury"])


def test_intersection_is_one_edge_whichever_street_is_listed_first():
    G = build_graph(_rows([("A ST", "B AVE", "BRONX", True), ("B AVE", "A ST", "BRONX", False),
                           ("A ST", "C AVE", "BRONX", True)]))
    e = G.edges["A ST | BRONX", "B AVE | BRONX"]
    assert e["crashes"] == 2 and e["injury_crashes"] == 1
    assert G.number_of_edges() == 2


def test_same_name_in_two_boroughs_is_two_streets():
    G = build_graph(_rows([("BROADWAY", "A ST", "MANHATTAN", True), ("BROADWAY", "A ST", "QUEENS", True)]))
    assert "BROADWAY | MANHATTAN" in G and "BROADWAY | QUEENS" in G
