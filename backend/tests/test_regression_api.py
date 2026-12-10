"""Regression audit, API level. Each test carries the ID used in docs/END_TO_END_TEST_REPORT.md.

Births used here are invented. 15 January 1990, 6.30 am, Bengaluru is the standing sample.
"""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from jyotisha import api as api_module
from jyotisha.api import app
from jyotisha.birth import BirthInput, calculate_birth_identity
from jyotisha.config import CalculationConfig
from jyotisha.dasha import running, vimshottari
from jyotisha.rules import evaluate

client = TestClient(app)
BASE = dict(birth_date="1990-01-15", birth_time="06:30:00", latitude=12.9716, longitude=77.5946,
            place_name="Bengaluru", timezone_id="Asia/Kolkata", config={"ayanamsha": "lahiri", "node_type": "mean"})
GRAHAS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]


def chart(**kw):
    body = {k: v for k, v in dict(BASE, **kw).items() if v is not ...}
    return client.post("/v1/chart", json=body)


def ask(question, **kw):
    return client.post("/v1/ask", json=dict(BASE, question=question, depth=kw.pop("depth", "simple"), **kw))


# ---------------- birth details ----------------

def test_REG_001_valid_birth_returns_a_complete_chart():
    r = chart()
    assert r.status_code == 200
    b = r.json()
    assert set(b) >= {"record", "analysis", "vargas", "dasha", "running", "rules", "transits"}
    assert b["record"]["birth_identity"]["janma_rashi"] == "Simha" and b["record"]["birth_identity"]["lagna"] == "Dhanu"


@pytest.mark.parametrize("field", ["birth_date", "birth_time", "latitude", "longitude"])
def test_REG_002_missing_required_field_is_rejected(field):
    assert chart(**{field: ...}).status_code == 422


@pytest.mark.parametrize("value", ["1990-02-30", "1900-02-29", "1990-13-01", "not a date", ""])
def test_REG_003_invalid_date_is_rejected(value):
    assert chart(birth_date=value).status_code == 422


def test_REG_004_future_date_is_rejected_with_a_clear_message():
    for d in ("2030-05-05", (datetime.now(timezone.utc) + timedelta(days=3)).date().isoformat()):
        r = chart(birth_date=d)
        assert r.status_code == 422 and r.json()["detail"]["error"] == "future_date"
        assert "future" in r.json()["detail"]["message"]


def test_REG_005_a_time_later_today_is_rejected_but_earlier_today_is_accepted():
    now = datetime.now(timezone.utc)
    later = now + timedelta(hours=2)
    r = chart(birth_date=later.date().isoformat(), birth_time=later.strftime("%H:%M:%S"), timezone_id="Etc/UTC", latitude=0.0, longitude=0.0)
    assert r.status_code == 422 and r.json()["detail"]["error"] == "future_date"
    earlier = now - timedelta(hours=2)
    ok = chart(birth_date=earlier.date().isoformat(), birth_time=earlier.strftime("%H:%M:%S"), timezone_id="Etc/UTC", latitude=0.0, longitude=0.0)
    assert ok.status_code == 200


@pytest.mark.parametrize("d", ["1200-01-01", "1200-12-31", "0800-06-01", "2400-01-01"])
def test_REG_006_date_outside_the_supported_range_is_rejected_cleanly(d):
    r = chart(birth_date=d)
    assert r.status_code == 422 and r.json()["detail"]["error"] in ("date_out_of_range", "future_date")
    assert "/" not in r.json()["detail"]["message"]          # no server file path in the message


def test_REG_007_old_but_supported_date_works_and_warns():
    r = chart(birth_date="1850-03-01")
    assert r.status_code == 200
    assert any("before 1970" in w for w in r.json()["record"]["warnings"])
    assert chart(birth_date="1201-01-01").status_code == 200          # first supported day
    assert chart(birth_date="1799-12-31").status_code == 200 and chart(birth_date="1800-01-01").status_code == 200      # data file seam


@pytest.mark.parametrize("value", ["25:00:00", "12:60:00", "noon", ""])
def test_REG_008_invalid_time_is_rejected(value):
    assert chart(birth_time=value).status_code == 422


@pytest.mark.parametrize("lat,lon", [(95, 77), (-91, 77), (90, 77), (12, 200), (12, -181)])
def test_REG_009_coordinates_out_of_range_are_rejected(lat, lon):
    assert chart(latitude=lat, longitude=lon).status_code == 422


def test_REG_010_unknown_place_returns_no_candidates_and_never_guesses():
    r = client.get("/v1/locations/search", params={"q": "zzzzqqq"})
    assert r.status_code == 200 and r.json()["candidates"] == [] and r.json()["requires_confirmation"] is True


def test_REG_011_ambiguous_city_returns_several_candidates_for_the_user_to_choose():
    c = client.get("/v1/locations/search", params={"q": "Springfield", "limit": 8}).json()["candidates"]
    assert len(c) >= 5 and len({(p["admin1"], p["country_code"]) for p in c}) >= 5
    assert all(p["timezone_id"] for p in c)


@pytest.mark.parametrize("query,country,zone", [("London", "GB", "Europe/London"), ("Tokyo", "JP", "Asia/Tokyo"),
                                               ("Sydney", "AU", "Australia/Sydney"), ("Nairobi", "KE", "Africa/Nairobi"),
                                               ("Toronto", "CA", "America/Toronto")])
def test_REG_012_locations_outside_india_resolve_with_their_own_time_zone(query, country, zone):
    c = client.get("/v1/locations/search", params={"q": query, "country": country}).json()["candidates"]
    assert c and c[0]["timezone_id"] == zone
    r = chart(latitude=c[0]["latitude"], longitude=c[0]["longitude"], timezone_id=None, place_name=query)
    assert r.status_code == 200 and r.json()["record"]["resolved_time"]["timezone_id"] == zone


def test_REG_013_historical_time_zone_offset_is_used():
    # India kept war time, UTC+06:30, in 1943. The modern offset is +05:30.
    r = chart(birth_date="1943-06-01", birth_time="12:00:00").json()["record"]["resolved_time"]
    assert r["utc_offset"] == "+06:30" and r["utc"].startswith("1943-06-01T05:30:00")


def test_REG_014_us_spring_forward_gap_is_rejected():
    r = chart(birth_date="2021-03-14", birth_time="02:30:00", latitude=34.05, longitude=-118.24, timezone_id="America/Los_Angeles")
    assert r.status_code == 422 and "did not exist" in r.json()["detail"]["message"]


def test_REG_015_us_fall_back_hour_asks_which_one_and_each_choice_differs():
    kw = dict(birth_date="2021-11-07", birth_time="01:30:00", latitude=34.05, longitude=-118.24, timezone_id="America/Los_Angeles")
    r = chart(**kw)
    assert r.status_code == 409 and len(r.json()["detail"]["options"]) == 2
    first, second = chart(fold=0, **kw).json()["record"], chart(fold=1, **kw).json()["record"]
    assert first["resolved_time"]["utc_offset"] == "-07:00" and second["resolved_time"]["utc_offset"] == "-08:00"
    gap = datetime.fromisoformat(second["resolved_time"]["utc"]) - datetime.fromisoformat(first["resolved_time"]["utc"])
    assert gap == timedelta(hours=1)
    assert first["grahas"]["Moon"]["longitude"] != second["grahas"]["Moon"]["longitude"]


def test_REG_016_one_second_either_side_of_midnight_is_continuous():
    before = chart(birth_date="1990-01-14", birth_time="23:59:59").json()["record"]
    after = chart(birth_date="1990-01-15", birth_time="00:00:00").json()["record"]
    assert before["resolved_time"]["utc"] == "1990-01-14T18:29:59+00:00" and after["resolved_time"]["utc"] == "1990-01-14T18:30:00+00:00"
    assert (after["julian_day_ut"] - before["julian_day_ut"]) * 86400 == pytest.approx(1.0, abs=0.01)
    assert abs(after["grahas"]["Moon"]["longitude"] - before["grahas"]["Moon"]["longitude"]) < 0.001


def test_REG_017_leap_day_is_accepted():
    assert chart(birth_date="2000-02-29").status_code == 200 and chart(birth_date="1996-02-29").status_code == 200


def test_REG_018_coordinates_on_two_sides_of_a_time_zone_border_use_different_zones():
    # El Paso, Texas (Mountain Time) and a point 150 km east in Texas (Central Time), same clock reading.
    west = chart(latitude=31.7619, longitude=-106.4850, timezone_id=None, place_name="West").json()["record"]["resolved_time"]
    east = chart(latitude=31.80, longitude=-104.00, timezone_id=None, place_name="East").json()["record"]["resolved_time"]
    assert west["timezone_id"] == "America/Denver" and east["timezone_id"] == "America/Chicago"
    assert west["utc"] != east["utc"]


def test_REG_019_open_ocean_coordinates_use_a_longitude_zone_and_say_so():
    r = chart(latitude=0.0, longitude=-30.0, timezone_id=None, place_name="Mid Atlantic").json()["record"]
    assert r["resolved_time"]["timezone_id"].startswith("Etc/")
    assert any("zone based on longitude alone" in w for w in r["warnings"])


def test_REG_020_place_name_is_length_limited_and_markup_is_harmless():
    assert chart(place_name="x" * 121).status_code == 422
    r = client.post("/v1/report.pdf", json=dict(BASE, place_name="<script>alert(1)</script> & <b>"))
    assert r.status_code == 200 and r.content[:5] == b"%PDF-"


# ---------------- birth identity, Kundli and positions ----------------

def test_REG_021_all_nine_grahas_appear_exactly_once_and_chart_agrees_with_table():
    b = chart().json()
    rec, d1 = b["record"], b["vargas"]["1"]["placements"]
    assert sorted(rec["grahas"]) == sorted(GRAHAS)
    assert sorted(d1) == sorted(GRAHAS + ["Lagna"])
    for n in GRAHAS:
        g = rec["grahas"][n]
        assert d1[n] == g["rashi_number"] == int(g["longitude"] // 30) + 1
        assert g["house"] == (g["rashi_number"] - rec["lagna"]["rashi_number"]) % 12 + 1
        assert b["analysis"]["planets"][n]["house"] == g["house"] and b["analysis"]["planets"][n]["sign"] == g["rashi"]
    assert d1["Lagna"] == rec["lagna"]["rashi_number"] and rec["lagna"]["house"] == 1


def test_REG_022_nodes_are_opposite_and_luminaries_are_never_retrograde():
    g = chart().json()["record"]["grahas"]
    assert abs((g["Ketu"]["longitude"] - g["Rahu"]["longitude"]) % 360 - 180) < 1e-9
    assert g["Sun"]["retrograde"] is False and g["Moon"]["retrograde"] is False
    for n in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
        assert g[n]["retrograde"] == (g[n]["speed_deg_per_day"] < 0)


def test_REG_023_combustion_flag_matches_the_separation_and_orb():
    for kw in ({}, {"birth_date": "2003-07-09", "birth_time": "14:20:00"}, {"birth_date": "1978-11-23", "birth_time": "03:05:00"}):
        p = chart(**kw).json()["analysis"]["planets"]
        for n in ("Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
            c = p[n]["combust"]
            assert c["is_combust"] == (c["separation"] <= c["orb"])


def test_REG_024_degree_formatting_is_degrees_minutes_seconds_within_range():
    rec = chart().json()["record"]
    for p in [rec["lagna"]] + list(rec["grahas"].values()):
        m = re.fullmatch(r"(\d{2})°(\d{2})'(\d{2}\.\d{2})\"", p["degrees_in_rashi_dms"])
        assert m and int(m[1]) < 30 and int(m[2]) < 60 and float(m[3]) < 60
        assert int(m[1]) + int(m[2]) / 60 + float(m[3]) / 3600 == pytest.approx(p["degrees_in_rashi"], abs=1e-5)


def test_REG_025_nakshatra_lord_and_pada_follow_from_the_longitude():
    lords = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
    rec = chart().json()["record"]
    for p in [rec["lagna"]] + list(rec["grahas"].values()):
        star = int(p["longitude"] // (360 / 27))
        assert p["nakshatra_number"] == star + 1 and p["nakshatra_lord"] == lords[star % 9]
        assert p["pada"] == int((p["longitude"] - star * 360 / 27) // (360 / 108)) + 1


def test_REG_026_editing_the_birth_time_changes_the_lagna_and_keeps_slow_planets():
    a, b = chart().json()["record"], chart(birth_time="12:30:00").json()["record"]
    assert a["lagna"]["rashi"] != b["lagna"]["rashi"] and a["fingerprint"] != b["fingerprint"]
    assert a["grahas"]["Saturn"]["rashi"] == b["grahas"]["Saturn"]["rashi"]


def test_REG_027_lagna_sign_change_is_located_and_consistent_on_both_sides():
    cfg, day = CalculationConfig(), date(1990, 1, 15)

    def lagna(seconds):
        t = (datetime.combine(day, time(0, 0)) + timedelta(seconds=seconds)).time()
        return calculate_birth_identity(BirthInput(day, t, 12.9716, 77.5946, "x", "Asia/Kolkata", None), cfg).lagna

    lo, hi = 6 * 3600, 8 * 3600                      # the Lagna leaves Dhanu in this window
    assert lagna(lo).rashi_number != lagna(hi).rashi_number
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if lagna(mid).rashi_number == lagna(lo).rashi_number else (lo, mid)
    before, after = lagna(lo), lagna(hi)
    assert after.rashi_number == before.rashi_number % 12 + 1
    assert before.degrees_in_rashi > 29.99 and after.degrees_in_rashi < 0.01


# ---------------- settings ----------------

def test_REG_028_ayanamsha_setting_shifts_every_point_by_the_same_amount():
    a = chart().json()["record"]
    for name, low, high in (("krishnamurti", 0.08, 0.11), ("raman", 1.40, 1.50)):
        b = chart(config={"ayanamsha": name, "node_type": "mean"}).json()["record"]
        shifts = [(b["grahas"][n]["longitude"] - a["grahas"][n]["longitude"]) % 360 for n in GRAHAS]
        assert max(shifts) - min(shifts) < 1e-6 and low < shifts[0] < high
        assert b["config"]["ayanamsha"] == name
    assert chart(config={"ayanamsha": "tropical", "node_type": "mean"}).status_code == 422


def test_REG_029_node_setting_changes_only_the_nodes():
    a, b = chart().json()["record"], chart(config={"ayanamsha": "lahiri", "node_type": "true"}).json()["record"]
    assert a["grahas"]["Rahu"]["longitude"] != b["grahas"]["Rahu"]["longitude"]
    for n in GRAHAS[:7]:
        assert a["grahas"][n]["longitude"] == b["grahas"][n]["longitude"]
    assert chart(config={"ayanamsha": "lahiri", "node_type": "osculating"}).status_code == 422


# ---------------- Dasha ----------------

def test_REG_030_three_dasha_levels_are_complete_continuous_and_total_120_years():
    d = chart().json()["dasha"]
    md = d["mahadashas"]
    assert len(md) == 9 and len({m["lord"] for m in md}) == 9 and sum(m["years"] for m in md) == 120
    for level in (md, [a for m in md for a in m["antardashas"]], [p for m in md for a in m["antardashas"] for p in a["pratyantardashas"]]):
        for x, y in zip(level, level[1:]):
            assert x["end"] == y["start"]                    # no gap and no overlap
    assert len([a for m in md for a in m["antardashas"]]) == 81
    assert len([p for m in md for a in m["antardashas"] for p in a["pratyantardashas"]]) == 729
    assert md[0]["start"] <= d["birth"] < md[0]["end"]       # birth falls inside the first period


def test_REG_031_birth_balance_matches_the_moon_position():
    b = chart().json()
    moon = b["record"]["grahas"]["Moon"]["longitude"]
    span = 360 / 27
    remaining = 1 - (moon % span) / span
    bal = b["dasha"]["balance_at_birth"]
    assert bal["fraction_remaining"] == pytest.approx(remaining, abs=1e-9)
    assert bal["years"] == pytest.approx(remaining * b["dasha"]["mahadashas"][0]["years"], abs=1e-7)


def test_REG_032_current_period_follows_the_date_and_boundaries_are_start_inclusive():
    birth = datetime(1990, 1, 15, 1, 0, tzinfo=timezone.utc)
    d = vimshottari(138.0228, birth)
    md2 = d["mahadashas"][1]
    edge = datetime.fromisoformat(md2["start"])
    assert running(d, edge)["mahadasha"]["lord"] == md2["lord"]
    assert running(d, edge - timedelta(seconds=1))["mahadasha"]["lord"] == d["mahadashas"][0]["lord"]
    then, later = running(d, datetime(2000, 1, 1, tzinfo=timezone.utc)), running(d, datetime(2050, 1, 1, tzinfo=timezone.utc))
    assert then["mahadasha"]["lord"] != later["mahadasha"]["lord"]
    for r in (then, later):
        assert r["mahadasha"]["start"] <= r["antardasha"]["start"] and r["antardasha"]["end"] <= r["mahadasha"]["end"]
        assert r["antardasha"]["start"] <= r["pratyantardasha"]["start"] and r["pratyantardasha"]["end"] <= r["antardasha"]["end"]


def test_REG_033_very_early_and_very_late_life_are_covered_or_reported_honestly():
    birth = datetime(1990, 1, 15, 1, 0, tzinfo=timezone.utc)
    d = vimshottari(138.0228, birth)
    assert running(d, birth)["mahadasha"]["lord"] == d["mahadashas"][0]["lord"]
    assert running(d, birth + timedelta(days=365.25 * 99)) is not None
    assert running(d, birth + timedelta(days=365.25 * 121)) is None          # past the 120 year cycle, no invented period


# ---------------- interpretation and rules ----------------

def _synthetic(**over):
    """A hand built chart for rule tests. Mesha Lagna. Every planet starts in a plain, unremarkable state."""
    lord_of_sign = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
    owns = {p: [i + 1 for i, lord in enumerate(lord_of_sign) if lord == p] for p in set(lord_of_sign)}
    place = {"Sun": 2, "Moon": 2, "Mars": 3, "Mercury": 3, "Jupiter": 3, "Venus": 3, "Saturn": 3}
    place.update(over.pop("houses", {}))
    planets = {}
    for n, h in place.items():
        planets[n] = {"name": n, "house": h, "sign_number": h, "sign": f"sign{h}", "owns_houses": owns[n], "dispositor": lord_of_sign[h - 1],
                      "dignity": {"status": "neutral sign", "strength": 0}, "combust": {"is_combust": False}, "aspects_houses": [],
                      "roles": [], "vargottama": False}
    for n, patch in over.pop("patch", {}).items():
        planets[n].update(patch)
    houses = {str(h): {"lord": lord_of_sign[h - 1]} for h in range(1, 13)}
    return {"planets": planets, "houses": houses, "lagna": {"lord": "Mars", "vargottama": False}, "exchanges": over.pop("exchanges", [])}


def _fired(chart_facts):
    return {r["rule_id"]: r for r in evaluate(chart_facts)}


def test_REG_034_hamsa_needs_dignity_and_a_kendra_and_is_not_given_for_either_alone():
    exalted = {"dignity": {"status": "exalted", "strength": 3}}
    assert "YOGA_HAMSA" in _fired(_synthetic(houses={"Jupiter": 4}, patch={"Jupiter": exalted}))
    assert "YOGA_HAMSA" not in _fired(_synthetic(houses={"Jupiter": 5}, patch={"Jupiter": exalted}))       # dignity, no kendra
    assert "YOGA_HAMSA" not in _fired(_synthetic(houses={"Jupiter": 4}))                                    # kendra, no dignity
    friend = {"dignity": {"status": "friend's sign", "strength": 1}}
    assert "YOGA_HAMSA" not in _fired(_synthetic(houses={"Jupiter": 10}, patch={"Jupiter": friend}))      # a favourable looking place is not enough


def test_REG_035_budhaditya_needs_the_same_sign_and_states_combustion():
    assert "YOGA_BUDHADITYA" not in _fired(_synthetic())                                     # Sun in 2, Mercury in 3. Adjacent is not enough
    plain = _fired(_synthetic(houses={"Mercury": 2}))["YOGA_BUDHADITYA"]
    assert "combust" not in plain["chart_facts"]
    burnt = _fired(_synthetic(houses={"Mercury": 2}, patch={"Mercury": {"combust": {"is_combust": True}}}))["YOGA_BUDHADITYA"]
    assert "combust" in burnt["chart_facts"]


def test_REG_036_dhana_needs_two_different_wealth_lords_actually_linked():
    # Mesha Lagna. Venus rules 2, Sun rules 5, Jupiter rules 9, Saturn rules 11.
    assert "YOGA_DHANA" not in _fired(_synthetic(houses={"Venus": 6, "Sun": 4, "Jupiter": 8, "Saturn": 10}))
    hit = _fired(_synthetic(houses={"Venus": 7, "Sun": 7, "Jupiter": 3, "Saturn": 9}))["YOGA_DHANA"]
    assert "Sun (lord of 5) and Venus (lord of 2) are linked by conjunction" in hit["chart_facts"]


def test_REG_037_viparita_needs_a_dusthana_lord_in_a_dusthana_and_flags_a_lagna_lord_conflict():
    assert "YOGA_VIPARITA_RAJA" not in _fired(_synthetic(houses={"Mercury": 3, "Mars": 1, "Jupiter": 3}))
    # Mercury rules 6 and sits in 12. Mars rules 8 and is the Lagna lord. Put Mars in 6.
    hit = _fired(_synthetic(houses={"Mercury": 12, "Mars": 6}))
    facts = hit["YOGA_VIPARITA_RAJA"]["chart_facts"]
    assert "The lord of house 6, Mercury, sits in house 12 (Harsha)" in facts
    assert "also the Lagna lord" in facts
    assert "LAGNA_LORD_WEAK" in hit                       # the contradictory reading is shown beside it, not hidden


def test_REG_038_parivartana_needs_a_true_exchange_and_is_classified():
    assert "YOGA_PARIVARTANA" not in _fired(_synthetic())
    kinds = {(2, 5): "Maha", (3, 5): "Khala", (6, 9): "Dainya"}
    for houses, kind in kinds.items():
        hit = _fired(_synthetic(exchanges=[{"planets": ["Sun", "Venus"], "houses": list(houses)}]))["YOGA_PARIVARTANA"]
        assert f"({kind} Parivartana)" in hit["chart_facts"]


def test_REG_039_lagna_lord_strength_rules_never_fire_together():
    strong = _fired(_synthetic(houses={"Mars": 10}, patch={"Mars": {"dignity": {"status": "exalted", "strength": 3}}}))
    assert "LAGNA_LORD_STRONG" in strong and "LAGNA_LORD_WEAK" not in strong
    weak = _fired(_synthetic(houses={"Mars": 8}))
    assert "LAGNA_LORD_WEAK" in weak and "LAGNA_LORD_STRONG" not in weak
    fallen = _fired(_synthetic(houses={"Mars": 4}, patch={"Mars": {"dignity": {"status": "debilitated", "strength": -3}}}))
    assert "LAGNA_LORD_WEAK" in fallen and "LAGNA_LORD_STRONG" not in fallen
    assert not {"LAGNA_LORD_STRONG", "LAGNA_LORD_WEAK"} & set(_fired(_synthetic(houses={"Mars": 3})))


def test_REG_040_weakening_factors_are_stated_beside_a_yoga_and_never_hidden():
    weak = {"dignity": {"status": "debilitated", "strength": -3}}
    hit = _fired(_synthetic(houses={"Jupiter": 2, "Moon": 2}, patch={"Jupiter": weak}))["YOGA_GAJAKESARI"]
    assert "Weakening factors" in hit["chart_facts"] and "Jupiter is debilitated" in hit["chart_facts"]
    clean = _fired(_synthetic(houses={"Jupiter": 2, "Moon": 5}, patch={"Jupiter": {"owns_houses": [9]}}))["YOGA_GAJAKESARI"]
    assert "Weakening factors" not in clean["chart_facts"]


def test_REG_041_every_fired_rule_exposes_condition_evidence_and_unverified_status():
    for kw in ({}, {"birth_date": "2003-07-09", "birth_time": "14:20:00"}, {"birth_date": "1978-11-23", "birth_time": "03:05:00"},
               {"birth_date": "1965-04-02", "birth_time": "21:45:00"}):
        for r in chart(**kw).json()["rules"]:
            assert r["condition"] and r["chart_facts"] and r["traditional_result"]
            assert r["verification_status"] == "unverified" and "not yet verified" in r["source_note"]


def test_REG_042_no_answer_quotes_a_classical_verse_or_names_a_text():
    texts = re.compile(r"Brihat Parashara|BPHS|Phaladeepika|Saravali|Jataka Parijata|shloka|sloka|verse \d|chapter \d", re.I)
    for q in ("Give me my full reading", "Do I have any yogas?", "Tell me about my career", "Which rules support this?", "Tell me about Saturn"):
        body = ask(q, context_topic="career").text
        assert not texts.search(body), q


def test_REG_043_all_sixteen_life_areas_answer_with_evidence_for_and_against_visible():
    areas = client.get("/v1/topics").json()["areas"]
    assert len(areas) == 16
    for a in areas:
        d = ask(f"Tell me about {a['label']}").json()
        assert d["topic"] == a["key"] and d["area_id"] == a["id"], a
        assert d["direct_answer"] and d["plain_answer"] and d["rating"]
        if a["key"] == "timing":                              # the integrative area is built from the Dasha, not from factor lists
            continue
        assert all(e.get("text") for e in d["evidence"])
        sections = {s["title"] for s in d["sections"]}
        assert "Supporting factors" in sections and "Contradictory factors" in sections and "Dasha timing" in sections


# ---------------- Consultation ----------------

def test_REG_044_empty_and_blank_questions_are_rejected():
    assert ask("").status_code == 422
    r = ask("    ")
    assert r.status_code == 422 and r.json()["detail"]["error"] == "empty_question"
    assert ask("x" * 401).status_code == 422


@pytest.mark.parametrize("depth", ["simple", "detailed", "expert", "teach"])
def test_REG_045_every_explanation_depth_answers_with_the_same_rating(depth):
    d = ask("How is my career?", depth=depth).json()
    assert d["topic"] == "career" and d["rating"] == ask("How is my career?").json()["rating"]


def test_REG_046_unknown_depth_is_rejected():
    assert ask("How is my career?", depth="bogus").status_code == 422


@pytest.mark.parametrize("question,topic", [("Tell me about Saturn", "planet:Saturn"), ("What is my current dasha?", "dasha"),
                                           ("Do I have any yogas?", "yogas"), ("What does the next five years look like?", "outlook")])
def test_REG_047_planet_dasha_yoga_and_outlook_questions_route_correctly(question, topic):
    d = ask(question).json()
    assert d["topic"] == topic and d["direct_answer"] and d["plain_answer"]


def test_REG_048_follow_up_questions_keep_the_topic_and_give_a_different_focused_answer():
    first = ask("How is my career?").json()
    against = ask("What argues against this?", context_topic=first["topic"]).json()
    rules = ask("Which rules support this?", context_topic=first["topic"]).json()
    assert against["topic"] == rules["topic"] == "career"
    assert len({first["direct_answer"], against["direct_answer"], rules["direct_answer"]}) == 3
    assert against["plain_answer"][0]["heading"] == "What could work against it"
    assert rules["plain_answer"][0]["heading"] == "What this reading is based on"
    assert against["rating"] == rules["rating"] == first["rating"]          # focus changes the explanation, never the verdict


def test_REG_049_a_follow_up_with_no_earlier_topic_is_not_guessed():
    d = ask("What argues against this?").json()
    assert d["topic"] == "unknown" and d["direct_answer"].startswith("I do not have sufficient verified chart evidence")
    assert d["support_category"] == "Insufficient evidence" or d.get("rating") in (None, "Unclear")


def test_REG_061_an_unrelated_question_mid_conversation_does_not_repeat_the_last_topic():
    for q in ("asdf qwer zxcv", "purple monkey dishwasher", "12345"):
        d = ask(q, context_topic="career").json()
        assert d["topic"] == "unknown", q
    assert ask("tell me more about this", context_topic="career").json()["topic"] == "career"
    assert ask("why?", context_topic="marriage").json()["topic"] == "marriage"


def test_REG_050_unsupported_and_refused_questions_say_so():
    assert ask("asdf qwer zxcv").json()["topic"] == "unknown"
    for q in ("When will I die?", "Which gemstone should I wear?", "What is my lucky number?"):
        d = ask(q).json()
        assert d["topic"] in ("declined", "unknown") and d["support_category"] in (None, "Insufficient evidence"), q
        assert "rating" not in d or not d["rating"] or d["rating"] == "Unclear"


def test_REG_051_yoga_answer_explains_each_yoga_for_this_chart_with_the_conditions_one_level_down():
    d = ask("Do I have any yogas?").json()
    heads = [b["heading"] for b in d["plain_answer"]]
    assert heads[0] == "How the combinations in your chart stand together"
    est = [b for b in d["plain_answer"] if ". Established" in b["heading"] or b["heading"].endswith("Well supported")]
    assert est and len(est) == len([s_ for s_ in d["sections"] if s_["title"].endswith("the astrological reasoning")])
    for b in est:
        text = " ".join(b["points"])
        for part in ("What it means for you.", "When it may become relevant.", "In your chart, overall."):
            assert part in text, (b["heading"], part)
    for sec in d["sections"][:-1]:
        assert sec["items"][0].startswith("Traditional meaning. ") and sec["items"][1].startswith("Why it forms in your chart. ") and sec["items"][2].startswith("Rule. ") and any(i.startswith(("Met.", "Not met.")) or ". " in i for i in sec["items"][1:])
    flat = str([d['direct_answer'], d['plain_answer'], d['sections']]).lower()   # provenance stays in d['rules'], which the page does not print under a reading
    assert "not yet verified" not in flat and "source status" not in flat and "not yet been checked" not in flat


# ---------------- landing preview, security, performance ----------------

def test_REG_052_sample_chart_is_real_engine_output_for_the_invented_birth():
    s = client.get("/v1/sample").json()
    real = chart(place_name="Bengaluru, India").json()
    assert s["record"]["birth_identity"] == real["record"]["birth_identity"]
    assert s["vargas"]["1"]["placements"] == real["vargas"]["1"]["placements"]
    assert "Sample" in s["label"]


def test_REG_053_security_headers_no_caching_and_no_cross_origin_access():
    r = chart()
    for h in ("content-security-policy", "x-content-type-options", "x-frame-options", "referrer-policy", "permissions-policy"):
        assert h in r.headers
    assert r.headers["cache-control"] == "no-store"
    pre = client.options("/v1/chart", headers={"Origin": "https://example.org", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in pre.headers
    assert "access-control-allow-origin" not in client.post("/v1/chart", json=BASE, headers={"Origin": "https://example.org"}).headers


def test_REG_054_errors_never_leak_paths_stack_traces_or_library_names():
    bodies = [chart(birth_date="1199-12-31").text, chart(birth_date="1200-01-03").text, chart(timezone_id="Mars/Olympus").text, chart(latitude=95).text,
              client.post("/v1/chart", content=b"{not json", headers={"Content-Type": "application/json"}).text,
              client.get("/v1/nope").text]
    for b in bodies:
        assert not re.search(r"Traceback|/home/|/app/|\.py\b|swisseph|site-packages", b), b[:200]


def test_REG_055_malformed_and_oversized_requests_are_rejected():
    assert client.post("/v1/chart", content=b"{not json", headers={"Content-Type": "application/json"}).status_code == 422
    assert client.post("/v1/chart", json=[1, 2, 3]).status_code == 422
    assert client.post("/v1/chart", json=dict(BASE, latitude="north")).status_code == 422
    assert client.get("/v1/chart").status_code == 405


def test_REG_056_rate_limiter_blocks_a_burst_and_recovers():
    key, now = "audit-test-client", 1000.0
    allowed = [api_module._allow(key, 5, now + i * 0.01) for i in range(8)]
    assert allowed == [True] * 5 + [False] * 3
    assert api_module._allow(key, 5, now + 61.0) is True          # the window slides


def test_REG_057_concurrent_requests_give_identical_results():
    def one(_):
        r = chart()
        return r.status_code, r.json()["record"]["fingerprint"], r.json()["record"]["grahas"]["Moon"]["longitude"]
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(one, range(36)))
    assert len(set(results)) == 1 and results[0][0] == 200


def test_REG_058_concurrent_different_charts_do_not_bleed_into_each_other():
    dates = [f"19{y}-0{m}-1{d}" for y in (61, 75, 88, 99) for m in (2, 7) for d in (0, 5)]
    alone = {d: chart(birth_date=d).json()["record"]["fingerprint"] for d in dates}
    with ThreadPoolExecutor(max_workers=8) as pool:
        together = dict(zip(dates * 3, pool.map(lambda d: chart(birth_date=d).json()["record"]["fingerprint"], dates * 3)))
    assert together == alone


def test_REG_059_repeated_chart_generation_is_stable():
    prints = {chart().json()["record"]["fingerprint"] for _ in range(15)}
    assert len(prints) == 1


def test_REG_060_no_birth_detail_is_written_to_server_logs(caplog):
    import logging
    with caplog.at_level(logging.DEBUG):
        chart(place_name="Quietville Marker 7421")
        ask("Tell me about my career", place_name="Quietville Marker 7421")
    text = caplog.text
    assert "Quietville" not in text and "1990-01-15" not in text and "06:30" not in text and "12.9716" not in text


def test_REG_062_shared_transit_scan_matches_a_direct_scan_from_the_exact_moment():
    """The scan of slow planet sign changes is shared per day. It must give what a scan from the exact instant gives."""
    from jyotisha import transits as T
    from jyotisha.ephemeris import SwissEphemerisEngine
    engine, cfg = SwissEphemerisEngine(), CalculationConfig()
    for at in (datetime(2026, 12, 9, 17, 41, 13, tzinfo=timezone.utc), datetime(2031, 3, 2, 0, 0, 1, tzinfo=timezone.utc),
               datetime(1999, 7, 30, 23, 59, 59, tzinfo=timezone.utc)):
        direct = [x for x in T._scan(engine, cfg, at, 365.25 * 5) if at < x[3] <= at + timedelta(days=365.25 * 5)]
        shared = T.transits(engine, cfg, 4, 8, at, 5.0)["ingresses"]
        assert [(n, T.RASHIS[s][0]) for n, _, s, _ in sorted(direct, key=lambda x: x[3])] == [(i["planet"], i["enters"]) for i in shared]
        for (_, _, _, when), i in zip(sorted(direct, key=lambda x: x[3]), shared):
            assert abs((datetime.fromisoformat(i["at"]) - when).total_seconds()) < 120
        assert len(shared) >= 8
    assert all(not isinstance(k, str) and "birth" not in repr(k).lower() for k in T._SCANS)      # the shared scan holds no birth detail


def test_REG_063_chart_calculation_stays_fast():
    import time as clock
    chart()
    started = clock.perf_counter()
    for _ in range(10):
        assert chart().status_code == 200
    assert (clock.perf_counter() - started) / 10 < 0.5          # generous. Measured at about 0.05 s on the audit machine


def test_REG_064_large_responses_are_compressed_and_keep_their_security_headers():
    r = client.post("/v1/chart", json=BASE, headers={"Accept-Encoding": "gzip"})
    assert r.headers.get("content-encoding") == "gzip" and r.headers["cache-control"] == "no-store"
    assert "content-security-policy" in r.headers and r.json()["record"]["birth_identity"]["lagna"] == "Dhanu"
    raw = len(client.post("/v1/chart", json=BASE, headers={"Accept-Encoding": "identity"}).content)
    assert int(r.headers["content-length"]) < raw / 4
    js = client.get("/static/app.js", headers={"Accept-Encoding": "gzip"})
    assert js.headers.get("content-encoding") == "gzip"
