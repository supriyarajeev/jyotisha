"""Simple and technical views of one answer. Same facts, different depth. Invented births only."""
import re
from datetime import date, datetime, time, timezone

import pytest
from fastapi.testclient import TestClient

from jyotisha import api, modes
from jyotisha.api import BirthInput, build_bundle
from jyotisha.consult import AREAS, SIGNIFIES

client = TestClient(api.app)
NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)
BIRTHS = [(date(1990, 1, 15), time(6, 30), 12.9716, 77.5946, "Asia/Kolkata"), (date(1975, 6, 15), time(12, 0), 13.0827, 80.2707, "Asia/Kolkata"),
          (date(1985, 3, 2), time(9, 15), 40.7128, -74.0060, "America/New_York")]
BUNDLES = [build_bundle(BirthInput(d, t, la, lo, "Test place", tz, None)) for d, t, la, lo, tz in BIRTHS]
BODY = {"birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.9716, "longitude": 77.5946, "place_name": "Bengaluru, India"}
JARGON = re.compile(r"\b(bhava|dispositor|kendra|trikona|dusthana|upachaya|naisargika|asta|vakri|parivartana|drishti|Vargottama|Lagna|Moolatrikona)\b")


def _text(a):
    return " ".join(p for b in a["plain_answer"] for p in b["points"])


def _points(a):
    return [p for b in a["plain_answer"] for p in b["points"]]


@pytest.mark.parametrize("i", range(3))
@pytest.mark.parametrize("name", list(SIGNIFIES))
def test_MODE_001_planet_views_differ_in_kind_and_share_every_fact(i, name):
    b = BUNDLES[i]
    e = b["analysis"]["planets"][name]
    simple, tech = modes.explain(b, f"planet:{name}", "simple", NOW), modes.explain(b, f"planet:{name}", "technical", NOW)
    assert [x["heading"] for x in simple["plain_answer"]] == ["What this placement means", "How it appears in your chart", "Why it may matter in everyday life",
                                                             "When it becomes particularly relevant", "Important qualifications"]
    heads = [x["heading"] for x in tech["plain_answer"]]
    assert heads[0] == "Placement and chart context" and heads[-1] == "Technical synthesis and limitations" and 7 <= len(heads) <= 9
    assert not set(_points(simple)) & set(_points(tech))                                   # no sentence appears in both
    assert not set(x["heading"] for x in simple["plain_answer"]) & set(heads)
    assert not JARGON.search(_text(simple)), JARGON.search(_text(simple))                  # the simple view stays in everyday words
    assert len(JARGON.findall(_text(tech))) >= 3 and len(_text(tech)) > 1.5 * len(_text(simple))
    for a in (simple, tech):                                                               # both rest on the same placement
        assert e["sign"] in _text(a) and f"{modes._ordinal(e['house'])} house" in _text(a), a["mode"]
    for fact in (e["degrees_dms"], e["nakshatra"], e["dispositor"], e["navamsa_sign"]):    # the technical view carries the detail
        assert fact in _text(tech) or fact in tech["direct_answer"], fact
    for p in e["conjunct"]:
        assert p in _text(simple) and p in _text(tech)
    assert all(x.get("kind") in ("Chart fact", "Traditional reading", "Limits") for x in tech["plain_answer"])
    assert all(x["points"] for x in simple["plain_answer"] + tech["plain_answer"])         # no empty section


@pytest.mark.parametrize("i", range(3))
def test_MODE_002_technical_view_invents_nothing(i):
    b = BUNDLES[i]
    c = b["analysis"]
    from jyotisha import guide
    audit = {y["name"]: y for y in guide.yoga_audit(b)}
    for name in SIGNIFIES:
        e = c["planets"][name]
        text = _text(modes.explain(b, f"planet:{name}", "technical", NOW))
        for other in SIGNIFIES:                                                            # conjunctions and aspects only where the chart has them
            assert (f"Conjunct {other} " in text) == (other in e["conjunct"]), (name, other)
            assert (f"Aspected by {other} " in text) == (other in e["aspected_by"]), (name, other)
        assert ("combust (asta)" in text) == bool((e.get("combust") or {}).get("is_combust"))
        assert ("retrograde (vakri)" in text) == bool(e.get("retrograde"))
        for m in re.finditer(r"([A-Z][A-Za-z ]+ Yoga): (Established under the selected rule|Partially met)", text):
            assert audit[m.group(1).strip()]["status"] == m.group(2) and name in audit[m.group(1).strip()]["planets"]
        assert "verse" in text and not re.search(r"BPHS|Brihat|Phaladeepika|Saravali|chapter \d|sloka \d", text)   # no made up citation


@pytest.mark.parametrize("i", range(3))
@pytest.mark.parametrize("key", ["career", "marriage", "wealth", "health"])
def test_MODE_003_area_views_differ_and_keep_the_same_classification(i, key):
    b = BUNDLES[i]
    simple, tech = modes.explain(b, key, "simple", NOW), modes.explain(b, key, "technical", NOW)
    assert simple["rating"] == tech["rating"]
    assert not set(_points(simple)) & set(_points(tech)) and not JARGON.search(" ".join(_points(simple)[:3]))
    assert "Supporting factors" in [x["heading"] for x in tech["plain_answer"]] or "Contradictory factors" in [x["heading"] for x in tech["plain_answer"]]


def test_MODE_004_dasha_views_differ():
    b = BUNDLES[0]
    simple, tech = modes.explain(b, "dasha", "simple", NOW), modes.explain(b, "dasha", "technical", NOW)
    assert simple["plain_answer"][0]["heading"] == "What a Dasha is" and "Convention" in [x["heading"] for x in tech["plain_answer"]]
    assert not set(_points(simple)) & set(_points(tech))


def test_MODE_005_the_mode_travels_through_the_api_and_is_never_guessed():
    first = client.post("/v1/ask", json={**BODY, "question": "Tell me about Rahu"}).json()
    assert first["topic"] == "planet:Rahu" and first["modes"] == ["simple", "technical"] and "mode" not in first
    got = {m: client.post("/v1/ask", json={**BODY, "question": "x", "context_topic": "planet:Rahu", "mode": m}).json() for m in ("simple", "technical")}
    for m, a in got.items():
        assert a["mode"] == m and a["topic"] == "planet:Rahu" and a["mode_version"] == modes.VERSION
    assert got["simple"]["plain_answer"] != got["technical"]["plain_answer"] and got["simple"]["direct_answer"] != got["technical"]["direct_answer"]
    assert first["direct_answer"] not in (got["simple"]["direct_answer"], got["technical"]["direct_answer"])
    # The wording of the question no longer decides the mode. The parameter does.
    crossed = client.post("/v1/ask", json={**BODY, "question": "Give me the technical interpretation", "context_topic": "planet:Rahu", "mode": "simple"}).json()
    assert crossed["mode"] == "simple" and crossed["plain_answer"] == got["simple"]["plain_answer"]
    again = client.post("/v1/ask", json={**BODY, "question": "x", "context_topic": "planet:Rahu", "mode": "technical"}).json()
    assert again["plain_answer"] == got["technical"]["plain_answer"]                         # asking twice gives the same view, never the other one
    assert client.post("/v1/ask", json={**BODY, "question": "x", "context_topic": "planet:Rahu", "mode": "expert"}).status_code == 422
    r = client.post("/v1/ask", json={**BODY, "question": "x", "context_topic": "nakshatra", "mode": "simple"})
    assert r.status_code == 422 and r.json()["detail"]["error"] == "no_such_mode"
    assert client.post("/v1/ask", json={**BODY, "question": "Which yogas are in my chart?"}).json()["modes"] == ["simple", "technical"]
    for q in ("Give me my full reading", "Tell me about my 10th house"):
        assert client.post("/v1/ask", json={**BODY, "question": q}).json()["modes"] == []     # no switch where there is only one answer
    for key in AREAS:
        assert modes.supports(key)
