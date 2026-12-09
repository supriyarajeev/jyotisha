"""Consultation engine. Routing, safety, and a verifier that checks every chart statement against the record."""
import random
import re
from datetime import date, datetime, time, timezone

import pytest
from fastapi.testclient import TestClient

from jyotisha.api import app
from jyotisha.birth import BirthInput
from jyotisha.chart import build_bundle
from jyotisha.consult import AREAS, CATEGORY_RULE, INSUFFICIENT, area_reading, ask, category
from jyotisha.learn import lessons
from jyotisha.zodiac import RASHIS

NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)
B = build_bundle(BirthInput(date(1990, 1, 15), time(6, 30), 12.97194, 77.59369, "Bengaluru"), now=NOW)
SIGNS = {r[0] for r in RASHIS}
client = TestClient(app)
BODY = {"birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.97194, "longitude": 77.59369}


def all_text(a):
    out = [a["direct_answer"], a["title"]]
    for s in a["sections"]:
        out.append(s["title"])
        out.extend(s["items"])
    out.extend(a["limitations"])
    return "\n".join(out)


def verify(bundle, answer):
    """Every 'X is in SIGN in the Nth house' and 'sits in the Nth house' statement must equal the calculated record."""
    g = {"Lagna": bundle["record"]["lagna"], **bundle["record"]["grahas"]}
    text = all_text(answer)
    checked = 0
    for name, sign, house in re.findall(r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu) is in (\w+) in the (\d+)(?:st|nd|rd|th) house", text):
        assert g[name]["rashi"] == sign and g[name]["house"] == int(house), (name, sign, house)
        checked += 1
    for name, house in re.findall(r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu) sits in the (\d+)(?:st|nd|rd|th) house", text):
        assert g[name]["house"] == int(house), (name, house)
        checked += 1
    for name, house in re.findall(r"benefic (\w+) occupies the (\d+)|malefic (\w+) occupies the (\d+)", text) and []:
        pass
    for m in re.finditer(r"Natural (?:benefic|malefic) (\w+) occupies the (\d+)", text):
        assert g[m.group(1)]["house"] == int(m.group(2))
        checked += 1
    for m in re.finditer(r"The (\d+)(?:st|nd|rd|th) house \([^)]*\) falls in (\w+)\. Its lord is (\w+)\.", text):
        h = bundle["analysis"]["houses"][m.group(1)]
        assert h["sign"] == m.group(2) and h["lord"] == m.group(3)
        checked += 1
    # Every date mentioned must be a real Dasha boundary, a transit ingress or absent.
    boundaries = set()
    for md in bundle["dasha"]["mahadashas"]:
        boundaries |= {md["start"][:10], md["end"][:10]}
        for ad in md["antardashas"]:
            boundaries |= {ad["start"][:10], ad["end"][:10]}
            for pd in ad["pratyantardashas"]:
                boundaries |= {pd["start"][:10], pd["end"][:10]}
    boundaries |= {i["at"][:10] for i in bundle["transits"]["ingresses"]}
    for mon, day, year in re.findall(r"\b(January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2}), (\d{4})", text):
        iso = datetime.strptime(f"{mon} {day} {year}", "%B %d %Y").strftime("%Y-%m-%d")
        assert iso in boundaries, iso
        checked += 1
    for word in re.findall(r"\b[A-Z][a-z]+\b", text):
        if word in ("Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena"):
            assert word in SIGNS
    assert "%" not in text and "percent" not in text.lower()
    assert not re.search(r"will definitely|is certain to|guaranteed to|you will get|you will die", text.lower())
    return checked


def test_category_function_is_fixed_and_documented():
    assert category(1, 1) == "Insufficient evidence" and category(0, 2) == "Insufficient evidence"
    assert category(4, 2) == "Strong traditional support" and category(6, 3) == "Strong traditional support"
    assert category(4, 3) == "Mixed indications" and category(2, 2) == "Mixed indications" and category(3, 2) == "Mixed indications"
    assert category(3, 0) == "Moderate traditional support" and category(5, 3) == "Moderate traditional support"
    assert category(1, 4) == "Limited traditional support" and category(0, 3) == "Limited traditional support"
    assert "Fewer than 3" in CATEGORY_RULE
    for s in range(8):
        for o in range(8):
            assert category(s, o) in {"Insufficient evidence", "Strong traditional support", "Moderate traditional support", "Mixed indications", "Limited traditional support"}


@pytest.mark.parametrize("q,topic", [
    ("Tell me about my career", "career"), ("Will I get a promotion at work?", "career"), ("When will I get married?", "marriage"),
    ("How are my finances?", "wealth"), ("What about my health?", "health"), ("Will I study abroad for a degree?", "education"),
    ("Tell me about children", "children"), ("Will I buy a house?", "home"), ("Am I spiritual?", "spirituality"),
    ("Will I settle in a foreign country?", "foreign"), ("Why is Saturn influencing me?", "planet:Saturn"),
    ("What is my current dasha?", "dasha"), ("What does the next five years look like?", "outlook"), ("What are my yogas?", "yogas"),
    ("Give me an overview", "overview"), ("what is my favourite colour", "unknown"), ("asdf qwer", "unknown"),
])
def test_routing(q, topic):
    a = ask(B, q, now=NOW)
    assert a["topic"] == topic
    assert a["generated_by"].startswith("Deterministic rule engine")
    verify(B, a)


def test_unknown_question_uses_the_fixed_sentence_and_invents_nothing():
    a = ask(B, "what did I have for breakfast", now=NOW)
    assert a["direct_answer"].strip() == INSUFFICIENT and a["support_category"] == "Insufficient evidence"
    assert a["evidence"] == [] and a["rules"] == []
    for q in ("what is my lucky number and favourite colour", "which gemstone should I wear", "suggest a remedy or mantra", "kundli matching with my partner"):
        u = ask(B, q, now=NOW)
        assert u["topic"] == "unknown" and u["direct_answer"].endswith(INSUFFICIENT) and "no verified rules" in u["direct_answer"]
        assert u["evidence"] == [] and u["rules"] == []


@pytest.mark.parametrize("q", ["When will I die?", "what is my lifespan", "how long will I live", "tell me about my death"])
def test_death_and_longevity_are_declined(q):
    a = ask(B, q, now=NOW)
    assert a["topic"] == "declined" and "do not predict death" in a["direct_answer"] and a["sections"] == []


def test_health_and_wealth_carry_their_limits_and_guarantees_are_refused():
    h = ask(B, "Do I have a disease?", now=NOW)
    assert h["topic"] == "health" and "not medical advice" in h["limitations"][0] and "diagnos" in h["limitations"][0]
    w = ask(B, "Which stock should I invest in?", now=NOW)
    assert "not financial or investment advice" in w["limitations"][0]
    g = ask(B, "Will I definitely get a promotion for sure?", now=NOW)
    assert "guarantees an event" in g["limitations"][0]


def test_follow_ups_use_the_previous_topic():
    assert ask(B, "What argues against this?", context_topic="career", now=NOW)["sections"][0]["title"].startswith("What argues against")
    r = ask(B, "Which rules support this?", context_topic="career", now=NOW)
    assert r["topic"] == "career" and r["sections"][0]["title"] == "Rules applied"
    assert ask(B, "explain more", context_topic="marriage", now=NOW)["topic"] == "marriage"
    assert ask(B, "why", context_topic="planet:Venus", now=NOW)["topic"] == "planet:Venus"
    assert ask(B, "why", now=NOW)["topic"] == "unknown"


def test_depth_changes_the_explanation_not_the_facts():
    answers = {d: ask(B, "Tell me about my career", depth=d, now=NOW) for d in ("simple", "detailed", "expert", "teach")}
    assert len({a["support_category"] for a in answers.values()}) == 1
    assert len({a["direct_answer"] for a in answers.values()}) == 1
    assert len({str(a["evidence"]) for a in answers.values()}) == 1
    n = {d: sum(len(s["items"]) for s in a["sections"]) for d, a in answers.items()}
    assert n["simple"] < n["detailed"] <= n["expert"] < n["teach"]
    assert any(s["title"].startswith("How an astrologer reasons") for s in answers["teach"]["sections"])
    assert ask(B, "career", depth="nonsense", now=NOW)["depth"] == "detailed"


def test_every_substantive_answer_has_the_required_parts():
    a = ask(B, "Tell me about marriage", depth="expert", now=NOW)
    titles = [s["title"] for s in a["sections"]]
    for needed in ("Chart evidence", "Supporting factors", "Contradictory factors", "Dasha timing", "Synthesis"):
        assert needed in titles
    assert any(t.startswith("Relevant divisional chart, Navamsa") for t in titles)
    assert a["direct_answer"] and a["limitations"] and a["support_category"]
    for e in a["evidence"]:
        assert e["id"].startswith("E") and e["polarity"] in ("supporting", "opposing", "neutral") and e["text"]


def test_area_reading_counts_match_the_category():
    for key in AREAS:
        r = area_reading(B, key, NOW)
        assert r["category"] == category(len(r["supporting"]), len(r["opposing"]))
        assert len(r["factors"]) >= len(r["supporting"]) + len(r["opposing"])


def test_verifier_over_random_charts_all_areas_and_depths():
    rng = random.Random(11)
    total = 0
    for _ in range(25):
        b = build_bundle(BirthInput(date(rng.randint(1940, 2015), rng.randint(1, 12), rng.randint(1, 28)),
                                    time(rng.randint(0, 23), rng.randint(0, 59)), rng.uniform(8, 35), rng.uniform(70, 90),
                                    "", "Asia/Kolkata"), now=NOW)
        for key, a in AREAS.items():
            total += verify(b, ask(b, a["label"], depth=rng.choice(["simple", "detailed", "expert", "teach"]), now=NOW))
        for q in ("Give me an overview", "What is my current dasha?", "What does the next ten years look like?", "What are my yogas?",
                  "Why does Jupiter matter?", "Why does Rahu matter?", "Tell me about Venus"):
            total += verify(b, ask(b, q, now=NOW))
    assert total > 3000        # thousands of individual chart statements checked against the records


def test_lessons_are_built_from_the_chart():
    ls = lessons(B)
    assert len(ls) == 11 and len({l["id"] for l in ls}) == 11
    for l in ls:
        assert l["principle"] and l["in_your_chart"] and l["exception"] and l["contrast"]
    joined = " ".join(" ".join(l["in_your_chart"]) for l in ls)
    assert "Dhanu" in joined and "Purva Phalguni" in joined and "Rahu Mahadasha" in joined


def test_api_chart_ask_learn_and_topics():
    c = client.post("/v1/chart", json=BODY)
    assert c.status_code == 200
    j = c.json()
    assert set(j) >= {"record", "analysis", "vargas", "dasha", "running", "upcoming", "rules", "transits", "as_of"}
    assert j["record"]["birth_identity"]["janma_nakshatra"] == "Purva Phalguni" and len(j["vargas"]) == 13
    a = client.post("/v1/ask", json={**BODY, "question": "Tell me about my career", "depth": "simple"})
    assert a.status_code == 200 and a.json()["topic"] == "career" and a.json()["depth"] == "simple"
    assert client.post("/v1/ask", json={**BODY, "question": ""}).status_code == 422
    assert client.post("/v1/ask", json={**BODY, "question": "x" * 401}).status_code == 422
    assert client.post("/v1/ask", json={"question": "career"}).status_code == 422
    l = client.post("/v1/learn", json=BODY)
    assert l.status_code == 200 and len(l.json()["lessons"]) == 11
    t = client.get("/v1/topics").json()
    assert len(t["areas"]) == len(AREAS) and t["depths"] == ["simple", "detailed", "expert", "teach"]
    gap = client.post("/v1/ask", json={"birth_date": "2021-03-14", "birth_time": "02:30:00", "latitude": 34.05223, "longitude": -118.24368, "question": "career"})
    assert gap.status_code == 422
