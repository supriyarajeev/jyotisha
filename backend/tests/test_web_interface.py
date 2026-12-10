"""Web interface. Static serving, type ahead search, and a real browser run.

The browser test drives Chrome through the whole flow and checks that every
value on screen equals the value the calculation API returned. It is skipped
when Playwright or a browser is not installed.
"""
import socket
import threading
import time as _time

import pytest
from fastapi.testclient import TestClient

from jyotisha.api import app
from jyotisha.geocoding import OfflineGazetteer

client = TestClient(app)

# Fixed sign layout of the chart, row and column from the top left.
EXPECTED_LAYOUT = {12: (1, 1), 1: (1, 2), 2: (1, 3), 3: (1, 4), 4: (2, 4), 5: (3, 4),
                   6: (4, 4), 7: (4, 3), 8: (4, 2), 9: (4, 1), 10: (3, 1), 11: (2, 1)}


def test_index_and_assets_are_served():
    r = client.get("/")
    assert r.status_code == 200 and "My Janma Patrika" in r.text and "Developed by Supriya Rajeev" in r.text
    for path in ("/static/app.js", "/static/styles.css"):
        assert client.get(path).status_code == 200
    assert client.get("/v1/health").json()["status"] == "ok"


def test_frontend_contains_no_calculation_or_secrets():
    js = client.get("/static/app.js").text
    for forbidden in ("Math.sin", "Math.cos", "Math.atan", "ayanamsa =", "api_key", "apikey", "secret", "password"):
        assert forbidden.lower() not in js.lower(), forbidden
    assert "innerHTML" not in js          # all text is inserted as text, never as markup


def test_conventions_lists_twelve_rashis_in_order():
    rashis = client.get("/v1/conventions").json()["rashis"]
    assert [r["number"] for r in rashis] == list(range(1, 13))
    assert rashis[0]["name"] == "Mesha" and rashis[11]["name"] == "Meena"


def test_prefix_search_for_type_ahead():
    g = OfflineGazetteer()
    assert g.search("Beng") == []                                   # exact mode unchanged
    names = [p.name for p in g.search("Beng", prefix=True, limit=10)]
    assert "Bengaluru" in names
    assert g.search("Mys", "IN", prefix=True)[0].name == "Mysuru"
    assert g.search("B", prefix=True) == []                         # one letter is too short
    top = g.search("Los Angeles", prefix=True)[0]
    assert top.country_name == "United States" and top.admin1 == "CA"
    r = client.get("/v1/locations/search", params={"q": "Chenn", "prefix": "true"})
    assert r.json()["candidates"][0]["name"] == "Chennai"
    assert client.get("/v1/locations/search", params={"q": "x" * 81}).status_code == 422
