"""Place search. Region names, display labels, qualifiers after the city name, and failure handling. Invented births only."""
import pytest
from fastapi.testclient import TestClient

from jyotisha import api
from jyotisha.geocoding import OfflineGazetteer

client = TestClient(api.app)
G = OfflineGazetteer()


def _labels(q, n=5):
    return [p.label for p in G.search(q, prefix=True, limit=n)]


@pytest.mark.parametrize("typed,label", [
    ("chikkaballapura", "Chikkaballapura, Karnataka, India"),
    ("bengaluru", "Bengaluru, Karnataka, India"),
    ("fremont, california", "Fremont, California, United States"),
    ("fremont california", "Fremont, California, United States"),
    ("fremont, ca", "Fremont, California, United States"),
    ("fremont, ohio", "Fremont, Ohio, United States"),
    ("austin", "Austin, Texas, United States"),
    ("mississauga", "Mississauga, Ontario, Canada"),
    ("cambridge, england", "Cambridge, England, United Kingdom"),
    ("london", "London, England, United Kingdom"),
    ("london, canada", "London, Ontario, Canada"),
    ("springfield, illinois", "Springfield, Illinois, United States"),
    ("paris texas", "Paris, Texas, United States"),
    ("new york", "New York City, New York, United States"),
    ("singapore", "Singapore"),
])
def test_GEO_001_labels_read_city_region_country(typed, label):
    assert _labels(typed)[0] == label


def test_GEO_002_a_qualifier_only_reorders_and_never_removes_or_invents():
    plain = {p.source_id for p in G.search("springfield", prefix=True, limit=25)}
    hinted = G.search("springfield, illinois", prefix=True, limit=25)
    assert {p.source_id for p in hinted} == plain and hinted[0].admin1 == "IL"
    assert G.search("fremont, atlantis", prefix=True, limit=3)[0].admin1 == "CA"          # an unknown region changes nothing
    assert G.search("zzzzqq, california", prefix=True) == [] and G.search("zzzzqq california", prefix=True) == []


def test_GEO_003_the_label_changes_nothing_that_is_calculated():
    by_name = G.search("chik ballapur")[0]
    by_other = G.search("chikkaballapura")[0]
    assert by_name.label != by_other.label                                                # only the wording shown differs
    for field in ("name", "latitude", "longitude", "timezone_id", "source_id", "admin1", "country_code"):
        assert getattr(by_name, field) == getattr(by_other, field)
    fremont = G.search("fremont, california")[0]
    assert (round(fremont.latitude, 5), round(fremont.longitude, 5), fremont.timezone_id) == (37.54827, -121.98857, "America/Los_Angeles")


def test_GEO_004_region_names_are_data_and_missing_ones_stay_missing():
    named = sum(1 for _, _, p in G._entries if p.admin1_name)
    assert named / len(G._entries) > 0.9
    for _, _, p in G._entries[:4000]:
        assert p.label.startswith(p.name) and p.label == p.label.strip()
        assert p.label in (p.name, f"{p.name}, {p.country_name}", f"{p.name}, {p.admin1_name}", f"{p.name}, {p.admin1_name}, {p.country_name}")
        if not p.admin1_name:
            assert p.label in (p.name, f"{p.name}, {p.country_name}")


@pytest.mark.parametrize("day,offset,abbr", [("1990-07-01", "-07:00", "PDT"), ("1990-01-15", "-08:00", "PST"), ("1975-06-15", "-07:00", "PDT")])
def test_GEO_005_fremont_time_zone_follows_the_date(day, offset, abbr):
    place = client.get("/v1/locations/search", params={"q": "fremont, california", "prefix": "true"}).json()["candidates"][0]
    assert place["label"] == "Fremont, California, United States" and place["admin1_name"] == "California"
    r = client.post("/v1/birth-identity", json={"birth_date": day, "birth_time": "12:00:00", "latitude": place["latitude"],
                                                 "longitude": place["longitude"], "place_name": place["label"], "timezone_id": place["timezone_id"]})
    assert r.status_code == 200
    resolved = r.json()["resolved_time"]
    assert resolved["utc_offset"] == offset and resolved["zone_abbreviation"] == abbr and resolved["local"].endswith("T12:00:00")


def test_GEO_006_a_place_data_failure_is_a_stated_503_with_no_internals(monkeypatch):
    class Broken:
        def search(self, *a, **k):
            raise RuntimeError("secret internal path /app/jyotisha")
    monkeypatch.setattr(api, "_gazetteer", lambda: Broken())
    r = client.get("/v1/locations/search", params={"q": "Fremont"})
    assert r.status_code == 503 and r.json()["detail"]["error"] == "location_lookup_unavailable"
    assert "secret" not in r.text and "Traceback" not in r.text and "RuntimeError" not in r.text
