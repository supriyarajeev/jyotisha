"""The fixed validation chart. 1 January 1990, 12.00 noon, Chennai. See docs/ASTRONOMICAL_VALIDATION.md.

tools/validate_fixture.py computes every quantity twice, once with the application and once
without any application function. This test holds the two within stated tolerances. No expected
value is typed in. PyMeeus is required, PyJHora is optional.
"""
import sys
from pathlib import Path

import pytest

pytest.importorskip("pymeeus")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import validate_fixture  # noqa: E402


@pytest.fixture(scope="module")
def report():
    return validate_fixture.main()


def test_AST_001_julian_day_agrees_to_within_the_ut1_correction(report):
    jd = report["julian_day"]
    assert jd["indep_jd_utc"] == pytest.approx(2447892.7708333, abs=1e-6)        # 1 January 1990, 06.30 UTC
    assert 0 < jd["difference_seconds"] < 0.9                                    # UT1 minus UTC is always under 0.9 s


def test_AST_002_lahiri_ayanamsha_agrees_with_the_definition_carried_by_precession(report):
    a = report["ayanamsha"]
    assert a["mean_difference_arcsec"] < 0.5 and a["applied_difference_arcsec"] < 0.5
    assert 23.70 < a["app_applied"] < 23.74


def test_AST_003_sun_and_planets_agree_with_vsop87_to_one_arcsecond(report):
    rows = {r["point"]: r for r in report["points"]}
    for n in ("Sun", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        assert rows[n]["difference_arcsec"] < 1.0, (n, rows[n]["difference_arcsec"])


def test_AST_004_moon_agrees_within_the_accuracy_of_the_meeus_lunar_theory(report):
    moon = next(r for r in report["points"] if r["point"] == "Moon")
    assert moon["difference_arcsec"] < 20.0


def test_AST_005_mean_node_agrees_with_the_meeus_polynomial(report):
    rows = {r["point"]: r for r in report["points"]}
    assert rows["Rahu"]["difference_arcsec"] < 1.0 and rows["Ketu"]["difference_arcsec"] < 1.0
    assert abs((rows["Ketu"]["app_longitude"] - rows["Rahu"]["app_longitude"]) % 360 - 180) < 1e-9


def test_AST_006_ascendant_agrees_with_sidereal_time_and_obliquity(report):
    lagna = report["points"][0]
    assert lagna["point"] == "Lagna" and lagna["difference_arcsec"] < 30.0       # 1 second of time moves the Lagna about 15 arcseconds


def test_AST_007_rashi_nakshatra_pada_and_lord_agree_for_every_point(report):
    assert len(report["points"]) == 10
    for r in report["points"]:
        assert r["classification_agrees"], r["point"]


def test_AST_008_retrograde_status_agrees_with_a_finite_difference_of_position(report):
    checked = [r for r in report["points"] if r.get("retrograde_agrees") is not None]
    assert len(checked) == 5 and all(r["retrograde_agrees"] for r in checked)


def test_AST_009_vimshottari_sequence_balance_and_current_periods_agree(report):
    d = report["dasha"]
    assert [m["app_lord"] for m in d["mahadashas"]] == [m["indep_lord"] for m in d["mahadashas"]]
    assert d["app_balance_years"] == pytest.approx(d["indep_balance_years"], abs=0.01)
    # The start dates inherit the Moon difference. One arcsecond of Moon moves a Mars period start by about 1.3 hours.
    assert max(m["start_difference_hours"] for m in d["mahadashas"]) < 24.0
    assert d["app_running"] == d["indep_running"]


def test_AST_010_pyjhora_agrees_once_conventions_are_aligned(report):
    if report["pyjhora"] == "not installed":
        pytest.skip("PyJHora is not installed")
    for r in report["points"]:
        assert r["pyjhora_difference_arcsec"] < 90.0, r["point"]                 # true versus apparent positions
    assert report["pyjhora"]["dasha_81_periods_same_lords"] is True
    assert report["pyjhora"]["dasha_worst_start_difference_seconds"] < 120
