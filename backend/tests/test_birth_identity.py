"""End to end birth identity, reproducibility, API and the golden chart harness."""
import csv
from datetime import date, time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from jyotisha.api import app
from jyotisha.birth import BirthInput, calculate_birth_identity
from jyotisha.config import CalculationConfig
from jyotisha.ephemeris import GRAHAS
from jyotisha.timeres import AmbiguousLocalTime
from jyotisha.zodiac import nakshatra_of, rashi_of

BLR = dict(latitude=12.97194, longitude=77.59369, place_name="Bengaluru")
SAMPLE = BirthInput(date(1990, 1, 15), time(6, 30), **BLR)
client = TestClient(app)


def test_record_is_complete_and_internally_consistent():
    rec = calculate_birth_identity(SAMPLE)
    assert list(rec.grahas) == list(GRAHAS)
    assert rec.input["timezone_id"] == "Asia/Kolkata"
    assert rec.resolved_time["utc"] == "1990-01-15T01:00:00+00:00"
    moon = rec.grahas["Moon"]
    assert rec.birth_identity["janma_rashi"] == moon.rashi == rashi_of(moon.longitude).name
    assert rec.birth_identity["janma_nakshatra"] == nakshatra_of(moon.longitude).name
    assert rec.birth_identity["nakshatra_pada"] == moon.pada
    assert rec.lagna.house == 1
    for p in rec.grahas.values():
        assert 0 <= p.longitude < 360 and 1 <= p.house <= 12 and 1 <= p.pada <= 4
        assert p.house == (p.rashi_number - rec.lagna.rashi_number) % 12 + 1
    assert abs((rec.grahas["Ketu"].longitude - rec.grahas["Rahu"].longitude) % 360 - 180) < 1e-9
    assert rec.grahas["Sun"].retrograde is False and rec.grahas["Sun"].speed_deg_per_day > 0.9
    assert 11.5 < rec.grahas["Moon"].speed_deg_per_day < 15.5
    assert rec.grahas["Rahu"].speed_deg_per_day < 0     # mean node always moves backward


def test_same_input_reproduces_identical_output():
    a, b = calculate_birth_identity(SAMPLE), calculate_birth_identity(SAMPLE)
    assert a.fingerprint == b.fingerprint
    da, db = a.to_dict(), b.to_dict()
    da.pop("calculated_at_utc"); db.pop("calculated_at_utc")
    assert da == db


def test_config_changes_fingerprint_and_positions_predictably():
    base = calculate_birth_identity(SAMPLE)
    raman = calculate_birth_identity(SAMPLE, CalculationConfig(ayanamsha="raman"))
    true_node = calculate_birth_identity(SAMPLE, CalculationConfig(node_type="true"))
    assert len({base.fingerprint, raman.fingerprint, true_node.fingerprint}) == 3
    shift = (raman.grahas["Moon"].longitude - base.grahas["Moon"].longitude) % 360
    assert 1.40 < shift < 1.50
    assert base.grahas["Sun"].longitude == true_node.grahas["Sun"].longitude
    assert abs(base.grahas["Rahu"].longitude - true_node.grahas["Rahu"].longitude) < 2.0


def test_one_minute_changes_the_moon_by_the_expected_amount():
    later = calculate_birth_identity(BirthInput(date(1990, 1, 15), time(6, 31), **BLR))
    base = calculate_birth_identity(SAMPLE)
    d = later.grahas["Moon"].longitude - base.grahas["Moon"].longitude
    assert d == pytest.approx(base.grahas["Moon"].speed_deg_per_day / 1440, rel=0.01)
    assert later.fingerprint != base.fingerprint


def test_boundary_warning_fires_when_lagna_is_near_a_sign_edge():
    # Scan one day minute by minute and find a moment where the Lagna is close to a boundary.
    hit = None
    for minute in range(0, 1440, 2):
        rec = calculate_birth_identity(BirthInput(date(1990, 1, 15), time(minute // 60, minute % 60), **BLR))
        d = rec.lagna.degrees_in_rashi
        if min(d, 30 - d) < 0.5:
            hit = rec
            break
    assert hit is not None
    assert any("Lagna is" in w and "sign boundary" in w for w in hit.warnings)


def test_ambiguous_time_propagates():
    with pytest.raises(AmbiguousLocalTime):
        calculate_birth_identity(BirthInput(date(2021, 11, 7), time(1, 30), 34.05223, -118.24368))


def test_invalid_coordinates_rejected():
    with pytest.raises(ValueError):
        calculate_birth_identity(BirthInput(date(2000, 1, 1), time(0, 0), 90.0, 0.0))


def test_api_birth_identity_and_errors():
    body = {"birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.97194, "longitude": 77.59369}
    r = client.post("/v1/birth-identity", json=body)
    assert r.status_code == 200
    j = r.json()
    direct = calculate_birth_identity(SAMPLE)
    assert j["birth_identity"]["janma_nakshatra"] == direct.birth_identity["janma_nakshatra"]
    assert j["grahas"]["Moon"]["longitude"] == direct.grahas["Moon"].longitude
    assert j["config"]["ayanamsha"] == "lahiri" and j["config"]["node_type"] == "mean"

    amb = client.post("/v1/birth-identity", json={"birth_date": "2021-11-07", "birth_time": "01:30:00",
                                                 "latitude": 34.05223, "longitude": -118.24368})
    assert amb.status_code == 409 and len(amb.json()["detail"]["options"]) == 2
    gap = client.post("/v1/birth-identity", json={"birth_date": "2021-03-14", "birth_time": "02:30:00",
                                                 "latitude": 34.05223, "longitude": -118.24368})
    assert gap.status_code == 422
    bad = client.post("/v1/birth-identity", json={**body, "config": {"ayanamsha": "made_up"}})
    assert bad.status_code == 422


def test_api_location_search_requires_confirmation():
    r = client.get("/v1/locations/search", params={"q": "Springfield"})
    assert r.status_code == 200 and r.json()["requires_confirmation"] is True and r.json()["count"] >= 3


# Golden charts. Rows are entered by a human from independently configured
# software (Jagannatha Hora, Drik Panchang) with the source recorded per row.
GOLDEN = Path(__file__).parent / "golden" / "reference_charts.csv"


def _golden_rows():
    with GOLDEN.open(newline="") as fh:
        return [r for r in csv.DictReader(fh) if r.get("id") and not r["id"].startswith("#")]


def test_golden_reference_charts():
    rows = _golden_rows()
    if not rows:
        pytest.skip("No independently verified reference charts entered yet. See TESTING.md section 5.")
    for r in rows:
        rec = calculate_birth_identity(
            BirthInput(date.fromisoformat(r["birth_date"]), time.fromisoformat(r["birth_time"]),
                       float(r["latitude"]), float(r["longitude"]), r["id"], r["timezone_id"] or None),
            CalculationConfig(ayanamsha=r["ayanamsha"] or "lahiri", node_type=r["node_type"] or "mean"),
        )
        tol = float(r["tolerance_arcmin"] or 1.0) / 60.0
        assert rec.birth_identity["janma_rashi"] == r["expected_janma_rashi"], r["id"]
        assert rec.birth_identity["janma_nakshatra"] == r["expected_nakshatra"], r["id"]
        assert rec.birth_identity["nakshatra_pada"] == int(r["expected_pada"]), r["id"]
        assert rec.birth_identity["lagna"] == r["expected_lagna"], r["id"]
        if r["expected_moon_longitude"]:
            assert abs(rec.grahas["Moon"].longitude - float(r["expected_moon_longitude"])) < tol, r["id"]
        if r["expected_lagna_longitude"]:
            assert abs(rec.lagna.longitude - float(r["expected_lagna_longitude"])) < tol, r["id"]
