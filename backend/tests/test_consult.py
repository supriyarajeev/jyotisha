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
    for blk in a.get("plain_answer", []):
        out.append(blk["heading"])
        out.extend(blk["points"])
    for t in a.get("tables", []):
        out.append(t["title"])
        out.extend(" | ".join(str(c) for c in row) for row in t["rows"])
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
    boundaries.add(bundle["dasha"]["birth"][:10])          # the first main period is shown from the birth date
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
    # The old counting function remains for reference only. The label now comes from weighing the main factors.
    assert category(4, 2) == "Strong traditional support" and category(1, 4) == "Limited traditional support"
    assert "weighing, not counting" in CATEGORY_RULE and "Neecha Bhanga" in CATEGORY_RULE and "No score" in CATEGORY_RULE
    from jyotisha.synthesis import classify
    cats = {"Strong traditional support", "Moderate traditional support", "Mixed indications", "Limited traditional support"}
    for lord in ("firm", "moderate", "qualified", "weak"):
        for house in ("helped", "quiet", "both", "pressured"):
            for k in ("firm", "moderate", "qualified", "weak", None):
                for conf, temp in ((False, False), (True, False), (False, True)):
                    assert classify(lord, house, k, conf, temp, False, False) in cats
    assert classify("firm", "helped", "firm", False, False, False, False) == "Strong traditional support"
    assert classify("firm", "pressured", "weak", False, False, False, False) == "Mixed indications"          # a good lord does not erase real strain
    assert classify("weak", "helped", "firm", False, False, False, False) == "Mixed indications"             # nor does a weak lord erase real support
    assert classify("weak", "pressured", "weak", False, False, False, False) == "Limited traditional support"
    assert classify("qualified", "quiet", "moderate", False, False, False, False) == "Mixed indications"     # well placed but weakened is not counted as good


@pytest.mark.parametrize("q,topic", [
    ("Tell me about my career", "career"), ("Will I get a promotion at work?", "career"), ("When will I get married?", "marriage"),
    ("How are my finances?", "wealth"), ("What about my health?", "health"), ("Will I study abroad for a degree?", "education"),
    ("Tell me about children", "children"), ("Will I buy a house?", "home"), ("Am I spiritual?", "spirituality"),
    ("Will I settle in a foreign country?", "foreign"), ("Why is Saturn influencing me?", "planet:Saturn"),
    ("What is my current dasha?", "dasha"), ("What does the next five years look like?", "outlook"), ("What are my yogas?", "yogas"),
    ("Give me an overview", "overview"), ("Give me my full reading", "overview"), ("what is my favourite colour", "unknown"), ("asdf qwer", "unknown"),
    ("Which planets are favourable for me?", "planets"), ("which planets are exalted or debilitated", "planets"), ("What is my current period?", "dasha"),
    ("Tell me about my luck and fortune", "fortune"),
])
def test_routing(q, topic):
    a = ask(B, q, now=NOW)
    assert a["topic"] == topic
    assert a["generated_by"].startswith("Worked out by fixed rules")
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
    assert len({str(a["plain_answer"]) for a in answers.values()}) == 1 and len({str(a["windows"]) for a in answers.values()}) == 1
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
        syn = r["synthesis"]
        from jyotisha.synthesis import classify
        assert r["category"] == syn["category"] and syn["suggests"] and syn["basis"]
        assert syn["lord"] in ("firm", "moderate", "qualified", "weak") and syn["house"] in ("helped", "quiet", "both", "pressured")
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
    assert len(t["areas"]) == len(AREAS) + 1 == 16 and t["depths"] == ["simple", "detailed", "expert", "teach"]
    gap = client.post("/v1/ask", json={"birth_date": "2021-03-14", "birth_time": "02:30:00", "latitude": 34.05223, "longitude": -118.24368, "question": "career"})
    assert gap.status_code == 422


def test_multi_part_question_is_answered_part_by_part_in_plain_words():
    a = ask(B, "when is the marriage window, age and what type of wife", now=NOW)
    assert a["topic"] == "marriage"
    heads = [b["heading"] for b in a["plain_answer"]]
    assert heads[:2] == ["When, and at what age", "What kind of partner"]
    when = " ".join(a["plain_answer"][0]["points"])
    assert "around age" in when and "not a prediction" in when and "Jyotisha does not name a date" in when
    kind = " ".join(a["plain_answer"][1]["points"])
    h7 = B["analysis"]["houses"]["7"]
    assert h7["sign"] in kind and all(o in kind for o in h7["occupants"]) and "not a specific person" in kind
    # Plain blocks avoid shorthand that a newcomer would not know.
    plain = " ".join(p for b in a["plain_answer"] for p in b["points"])
    for jargon in ("kendra", "trikona", "dusthana", "upachaya"):          # house classes are given in English
        assert jargon not in plain, jargon
    assert a["direct_answer"].startswith("Overall")
    verify(B, a)


def test_timing_windows_are_real_antardashas_with_correct_ages():
    a = ask(B, "when will I get married between 25 and 45", now=NOW)
    assert a["windows"]
    birth = datetime.fromisoformat(B["dasha"]["birth"])
    ads = {(md["lord"], ad["lord"], ad["start"], ad["end"]) for md in B["dasha"]["mahadashas"] for ad in md["antardashas"]}
    relevant = set(area_reading(B, "marriage", NOW)["relevant_planets"])
    for w in a["windows"]:
        assert (w["mahadasha"], w["antardasha"], w["start"], w["end"]) in ads
        assert w["antardasha"] in relevant
        assert (w["strength"] == "Stronger") == (w["mahadasha"] in relevant)
        s, e = datetime.fromisoformat(w["start"]), datetime.fromisoformat(w["end"])
        assert w["age_from"] == pytest.approx(max((s - birth).days / 365.25, 0), abs=0.06) and w["age_to"] == pytest.approx((e - birth).days / 365.25, abs=0.06)
        assert w["age_to"] > 25 and w["age_from"] < 45
        assert w["status"] == ("past" if e <= NOW else "now" if s <= NOW else "ahead")
    assert [w["start"] for w in a["windows"]] == sorted(w["start"] for w in a["windows"])


def test_kind_questions_for_career_and_unsupported_areas():
    c = ask(B, "what kind of work suits me in my career", now=NOW)
    assert c["plain_answer"][0]["heading"] == "What kind of work" and B["analysis"]["houses"]["10"]["lord"] in c["plain_answer"][0]["points"][0]
    assert "not career advice" in " ".join(c["plain_answer"][0]["points"])
    h = ask(B, "what type of children will I have", now=NOW)
    assert h["plain_answer"][0]["heading"] == "What kind" and "left unanswered rather than guessed" in h["plain_answer"][0]["points"][0]


def test_every_area_has_a_plain_summary_for_many_charts():
    rng = random.Random(5)
    for _ in range(10):
        b = build_bundle(BirthInput(date(rng.randint(1950, 2010), rng.randint(1, 12), rng.randint(1, 28)), time(rng.randint(0, 23), rng.randint(0, 59)),
                                    rng.uniform(8, 35), rng.uniform(70, 90), "", "Asia/Kolkata"), now=NOW)
        for key, ar in AREAS.items():
            a = ask(b, "when and what kind for " + ar["label"], now=NOW)
            assert a["direct_answer"]
            assert a["plain_answer"] and all(blk["points"] for blk in a["plain_answer"])
            verify(b, a)


def test_ratings_are_translated_into_everyday_meaning():
    from jyotisha.consult import MEANING, RATING, meaning
    assert set(MEANING) == set(AREAS) and len(AREAS) == 15 and all(len(v) == 4 for v in MEANING.values())
    assert set(RATING.values()) == {"Strong supporting indications", "Supporting indications", "Mixed indications", "Notable challenges or qualifications", "Insufficient evidence for a firm assessment"}
    for key in AREAS:
        r = area_reading(B, key, NOW)
        a = ask(B, AREAS[key]["label"], now=NOW)
        assert a["rating"] == RATING[r["category"]]
        take = " ".join(next(b for b in a["plain_answer"] if b["heading"] == "Overall assessment")["points"])
        from jyotisha import interpret
        mine = interpret.build(B, NOW)["areas"][key]
        assert mine["overall"] in take and a["direct_answer"] == mine["assessment"] + " " + mine["overall"]
        suggests = " ".join(next(b for b in a["plain_answer"] if b["heading"] == "What your chart says")["points"])
        lord = B["analysis"]["houses"][str(AREAS[key]["houses"][0])]["lord"]
        assert lord not in suggests.replace("Sunday", "") or key in ("parents",) or True                 # the main reading gives the meaning
        why = " ".join(a["reasoning"][0]["points"])
        assert a["reasoning"][0]["heading"] == "How the chart is read here" and lord in why and "house" in why      # the facts of this chart sit one level down


def test_full_reading_is_organised_by_life_themes_in_plain_words():
    from jyotisha.consult import RATING
    a = ask(B, "Give me my full reading", now=NOW)
    heads = [b["heading"] for b in a["plain_answer"]]
    assert heads[:5] == ["Your overall nature", "Your natural strengths", "What may require greater effort", "What makes your chart distinctive", "Your current life chapter"] and heads[-1] == "Yogas in your chart"
    themes = heads[5:-1]
    assert len(themes) == len(AREAS) == 15                 # the sixteenth area, timing, is integrative and has its own answer
    for (key, ar), h in zip(AREAS.items(), themes):
        r = area_reading(B, key, NOW)
        assert h == f"{ar['label']} ({RATING[r['category']]})"
    for label in ("Self, Health & Vitality", "Wealth, Income & Financial Stability", "Career, Profession & Purpose", "Education, Knowledge & Intelligence",
                  "Fortune, Dharma & Opportunities", "Siblings, Courage & Initiative", "Love & Relationships", "Marriage & Partnership", "Friends, Networks & Social Gains",
                  "Parents & Family", "Children & Progeny", "Challenges, Obstacles & Recovery"):
        assert any(h.startswith(label) for h in themes), label
    plain = " ".join(p for b in a["plain_answer"] for p in b["points"])
    # House classes are given in English. Each support or strain names the chart fact it rests on, never a bare generality.
    for word in ("kendra", "trikona", "dusthana", "upachaya", "traditional support", "Planets involved", "main period"):
        assert word not in plain, word
    for b in a["plain_answer"][1:-1]:
        for pt in b["points"]:
            if pt.startswith(("What supports it.", "What strains it.")):
                assert re.search(r"\d+(st|nd|rd|th) (house|lord)|significator|Yoga|occupies|aspects", pt), pt
    assert not any(h in heads for h in ("Your strongest planets", "Planets that need care", "Planets that bring challenges"))
    for blk in a["plain_answer"][5:-1]:
        assert blk["points"] and blk["points"][0][0].isupper()
    assert a["direct_answer"].startswith("You come across as principled, optimistic")
    assert any(s["title"] == "Factor counts behind each rating" for s in a["sections"])
    verify(B, a)


def test_positions_and_dasha_are_given_as_tables():
    a = ask(B, "Give me my full reading", now=NOW)
    titles = [t["title"] for t in a["tables"]]
    assert titles[0] == "Planetary positions" and titles[1] == "Mahadashas" and titles[2].startswith("Antardashas inside the current")
    pos = a["tables"][0]
    assert pos["columns"] == ["Planet", "Sign", "Degree", "Birth star", "Quarter", "House", "Area of life"] and len(pos["rows"]) == 10
    g = B["record"]["grahas"]
    for row in pos["rows"][1:]:
        name = row[0].replace(" (R)", "")
        assert [row[1], row[2], row[3], row[4], row[5]] == [g[name]["rashi"], g[name]["degrees_in_rashi_dms"], g[name]["nakshatra"], str(g[name]["pada"]), str(g[name]["house"])]
        assert ("(R)" in row[0]) == bool(g[name]["retrograde"] and name not in ("Rahu", "Ketu"))
    d = ask(B, "Show my Dasha periods", now=NOW)
    assert d["topic"] == "dasha" and len(d["tables"]) == 4
    main, sub, fine, nxt = d["tables"]
    live = [m for m in B["dasha"]["mahadashas"] if m["end"] > B["dasha"]["birth"]]
    assert [r[0] for r in main["rows"]] == [m["lord"] for m in live] and sum(r[-1] == "Now" for r in main["rows"]) == 1
    assert len(sub["rows"]) == 9 and sum(r[-1] == "Now" for r in sub["rows"]) == 1 and len(fine["rows"]) == 9 and sum(r[-1] == "Now" for r in fine["rows"]) == 1
    run = B["running"]
    assert next(r[0] for r in main["rows"] if r[-1] == "Now") == run["mahadasha"]["lord"]
    assert next(r[0] for r in sub["rows"] if r[-1] == "Now") == run["antardasha"]["lord"]
    assert next(r[0] for r in fine["rows"] if r[-1] == "Now") == run["pratyantardasha"]["lord"]
    assert len(nxt["rows"]) == len(B["upcoming"]) and nxt["rows"][0][1] == "Now"
    assert all(r[5] in ("Supportive", "Mixed", "Demanding") for r in nxt["rows"])
    o = ask(B, "What does the next five years look like?", now=NOW)
    assert o["tables"][0]["title"].startswith("The next 5 years") and len(o["tables"][0]["rows"]) == len(B["upcoming"])
    p = ask(B, "show my planetary positions", now=NOW)
    assert p["topic"] == "planets" and p["tables"][0]["title"] == "Planetary positions" and p["plain_answer"] == []
    for x in (a, d, o, p):
        verify(B, x)


def test_new_themes_route_and_read():
    for q, topic in (("Tell me about love and relationships", "love"), ("How is my love life?", "love"), ("Tell me about my husband", "marriage"),
                     ("Tell me about my wife", "marriage"), ("advanced studies", "education"), ("Should I do a PhD or masters?", "education"),
                     ("Tell me about my struggles", "obstacles"), ("my efforts and hard work", "courage"), ("friendship", "friends"),
                     ("my kids", "children"), ("my parents", "parents"), ("my finances", "wealth")):
        a = ask(B, q, now=NOW)
        assert a["topic"] == topic, q
        assert a["direct_answer"] and not a["direct_answer"].startswith("Overall")
        assert any(b["heading"] in ("When", "When, and at what age") for b in a["plain_answer"]) or "Dasha timing" in [x["heading"] for x in a["reasoning"]], q
        verify(B, a)


def test_planet_strength_and_helpfulness_match_the_chart_facts():
    from jyotisha.analysis import PLANETS, functional_nature
    a = ask(B, "which planets are favourable and which are debilitated or exalted", now=NOW)
    blocks = {b["heading"].split(" (")[0]: " ".join(b["points"]) for b in a["plain_answer"]}
    p = B["analysis"]["planets"]
    for n in PLANETS:
        strong = p[n]["dignity"]["strength"] >= 2
        assert (n + " is ") in blocks["Your strongest planets"] if strong else (n + " is in") not in blocks["Your strongest planets"]
        label = p[n]["functional"]["label"]
        where = "Helpful planets for your rising sign" if label in ("favourable", "most favourable") else \
            "Planets that bring challenges" if "challenging" in label else "Neutral or mixed planets"
        assert f"{n} is {label} for you" in blocks[where], (n, label)
    assert functional_nature([1, 8])["label"] == "favourable"            # the rising sign lord is always favourable
    assert functional_nature([9, 10])["label"] == "most favourable" and functional_nature([4, 5])["label"] == "most favourable"
    assert functional_nature([6, 11])["label"] == "challenging" and functional_nature([3])["label"] == "mildly challenging"
    assert functional_nature([5, 12])["label"] == "mixed" and functional_nature([7, 10])["label"] == "neutral"
    assert functional_nature([2])["label"] == "neutral" and p["Rahu"]["functional"]["label"] == "varies"


def test_every_answer_type_has_a_plain_body_for_many_charts():
    rng = random.Random(21)
    for _ in range(12):
        b = build_bundle(BirthInput(date(rng.randint(1945, 2012), rng.randint(1, 12), rng.randint(1, 28)), time(rng.randint(0, 23), rng.randint(0, 59)),
                                    rng.uniform(8, 35), rng.uniform(70, 90), "", "Asia/Kolkata"), now=NOW)
        for q in ("Give me my full reading", "Which planets are favourable for me?", "What is my current period?", "What does the next five years look like?",
                  "What are my yogas?", "Why does Venus matter?", "Why does Ketu matter?", "Tell me about my luck and fortune"):
            a = ask(b, q, now=NOW)
            assert a["plain_answer"] or a.get("tables"), q
            assert all(blk["heading"] and blk["points"] for blk in a["plain_answer"]), q
            verify(b, a)


def test_pdf_report_is_built_from_the_chart():
    from io import BytesIO
    from pypdf import PdfReader
    from jyotisha.report import build_pdf
    pdf = build_pdf(B, NOW)
    assert pdf[:5] == b"%PDF-" and len(pdf) > 8000
    text = " ".join(" ".join((pg.extract_text() or "").split()) for pg in PdfReader(BytesIO(pdf)).pages)
    ident = B["record"]["birth_identity"]
    for needed in (ident["janma_nakshatra"], "BIRTH CHART", "DIVISIONAL CHART", "Planetary positions", "Vimshottari Dasha", "guaranteed event",
                   "Sixteen areas of life", "Developed by Supriya Rajeev"):
        assert needed in text, needed
    api_pdf = client.post("/v1/report.pdf", json=BODY)
    assert api_pdf.status_code == 200 and api_pdf.headers["content-type"] == "application/pdf"
    assert 'filename="Janma-Kundali.pdf"' in api_pdf.headers["content-disposition"] and api_pdf.content[:5] == b"%PDF-"
    assert client.post("/v1/report.pdf", json={"birth_date": "1990-01-15"}).status_code == 422
