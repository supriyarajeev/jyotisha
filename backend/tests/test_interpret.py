"""The one interpretation of a chart, and every feature that reads from it. Invented births only."""
import io
import random
import re
from datetime import date, datetime, time, timezone

import pypdf
import pytest
from fastapi.testclient import TestClient

from jyotisha import api, consult, guide, interpret, modes, synthesis
from jyotisha.api import BirthInput, build_bundle
from jyotisha.report import build_pdf

client = TestClient(api.app)
NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)
BIRTHS = [(date(1990, 1, 15), time(6, 30), 12.9716, 77.5946, "Asia/Kolkata"), (date(1975, 6, 15), time(12, 0), 13.0827, 80.2707, "Asia/Kolkata"),
          (date(1985, 3, 2), time(9, 15), 40.7128, -74.0060, "America/New_York"), (date(1996, 2, 29), time(23, 58), 51.5074, -0.1278, "Europe/London"),
          (date(1990, 1, 1), time(12, 0), 13.0827, 80.2707, "Asia/Kolkata")]


def _bundle(i):
    d, t, la, lo, tz = BIRTHS[i]
    return build_bundle(BirthInput(d, t, la, lo, "Test place", tz, None), now=NOW)


BUNDLES = [_bundle(i) for i in range(len(BIRTHS))]
FULL = [interpret.build(b, NOW) for b in BUNDLES]
AREA_KEYS = ("interpretation", "strengths", "challenges", "everyday", "timing")
YOGA_KEYS = ("in_chart", "in_life", "timing")
REPEATED = ("not yet verified", "source not verified", "verse level source", "no classical source is cited", "source status", "not yet been checked")
OVERSOLD = ("guarantee", "will definitely", "destined", "certainly will", "powerful yoga", "extremely powerful", "you will become", "you will be rich")


def _squash(s):
    return re.sub(r"\s+", " ", s)


def _pdf(bundle, kind):
    return _squash(" ".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(build_pdf(bundle, NOW, kind))).pages))


def _random_bundles(n, seed=7):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        d = date(rnd.randint(1950, 2015), rnd.randint(1, 12), rnd.randint(1, 28))
        out.append(build_bundle(BirthInput(d, time(rnd.randint(0, 23), rnd.randint(0, 59)), rnd.uniform(-45, 60), rnd.uniform(-120, 140), "Test place", "UTC", None), now=NOW))
    return out


@pytest.mark.parametrize("i", range(len(BIRTHS)))
def test_INT_001_one_interpretation_object_with_a_version_and_every_part(i):
    f = FULL[i]
    assert f["version"] == interpret.VERSION and f["as_of"] == "2026-12-10" and f["fingerprint"] == BUNDLES[i]["record"]["fingerprint"][:16]
    assert interpret.build(BUNDLES[i], NOW) is f                                   # built once, reused by every feature
    assert set(f["areas"]) == set(consult.AREAS) and len(f["areas"]) == 15
    for key, a in f["areas"].items():
        for part in AREA_KEYS:
            assert a[part] and all(isinstance(p, str) and p.strip() and p.strip()[-1] in ".?" for p in a[part]), (key, part)
        assert a["overall"] == consult.meaning(key, a["category"]) and a["takeaway"].startswith(a["overall"])
        assert a["category"] in interpret.ORDER
    o = f["overview"]
    assert o["title"] == "Your horoscope at a glance" and 4 <= len(o["points"]) <= 7
    assert BUNDLES[i]["analysis"]["lagna"]["sign"] in o["points"][0] and BUNDLES[i]["record"]["birth_identity"]["janma_nakshatra"] in o["points"][1]


@pytest.mark.parametrize("i", range(len(BIRTHS)))
def test_INT_002_every_established_yoga_is_explained_for_this_chart_from_real_placements(i):
    b, y = BUNDLES[i], FULL[i]["yogas"]
    c = b["analysis"]
    audit = {a["rule_id"]: a for a in guide.yoga_audit(b)}
    assert {e["rule_id"] for e in y["established"]} == {k for k, a in audit.items() if a["status"] == guide.ESTABLISHED}
    for e in y["established"]:
        for part in YOGA_KEYS:
            assert e[part], (e["name"], part)
        assert e["traditional"] and e["conclusion"].startswith(e["name"] + " is ") and e["status"] in interpret.TIER_WORDS.values()
        assert e["strengthens"] or e["limits"] or e["tier"] == "qualified"
        text = " ".join(e["in_chart"] + e["strengthens"] + e["limits"])
        # Every placement the reading states is the chart's own. Nothing is invented.
        for planet, house in re.findall(r"(?:The )?(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn)[^.]*? sits? in (?:the|your) (\d+)(?:st|nd|rd|th) house", text):
            assert c["planets"][planet]["house"] == int(house), (e["name"], planet, house)
        for planet, sign in re.findall(r"(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn) is strong by sign in (\w+)", text):
            assert c["planets"][planet]["sign"] == sign
        named = set(re.findall(r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu)\b", " ".join(e["strengthens"] + e["limits"])))
        assert named <= set(e["planets"]) | set(p for q in e["planets"] for p in c["planets"][q]["conjunct"]) | {"Sun"}, (e["name"], named)
        assert e["reasoning"]["rule"] == audit[e["rule_id"]]["rule"] and len(e["reasoning"]["conditions"]) == len(audit[e["rule_id"]]["conditions"])


def test_INT_003_the_same_yoga_reads_differently_in_different_charts():
    assert sum(1 for f in FULL if f["yogas"]["established"]) >= 3 and any(not f["yogas"]["established"] for f in FULL) or all(f["yogas"]["established"] for f in FULL)
    seen = {}
    for i, f in enumerate(FULL):
        for e in f["yogas"]["established"]:
            seen.setdefault(e["rule_id"], []).append((i, e))
    shared = {k: v for k, v in seen.items() if len(v) >= 2}
    assert "YOGA_RAJA" in shared and len(shared) >= 2
    for rid, pairs in shared.items():
        trad = {e["traditional"] for _, e in pairs}
        assert len(trad) == 1                                                       # the traditional meaning is the same everywhere
        assert len({" ".join(e["in_chart"]) for _, e in pairs}) == len(pairs), rid   # what it means in the chart never is
        assert len({" ".join(e["in_life"]) + e["conclusion"] for _, e in pairs}) == len(pairs), rid
        assert len({" ".join(e["timing"]) for _, e in pairs}) == len(pairs), rid


def test_INT_004_strength_follows_the_condition_of_the_planets_and_never_the_name_alone():
    tiers = set()
    for b in BUNDLES + _random_bundles(60):
        c = b["analysis"]
        for e in interpret.build(b, NOW)["yogas"]["established"]:
            tiers.add(e["tier"])
            states = [synthesis.condition(c, p) for p in e["planets"]]
            if e["tier"] == "well supported":
                assert not any(s["combust"] or s["debilitated"] or s["place"] == "difficult" for s in states), (e["name"], states)
                assert not e["limits"] or all("unfriendly" in x for x in e["limits"]) or not any("combust" in x or "weakest" in x for x in e["limits"])
            if any(s["verdict"] == "weak" for s in states):
                assert e["tier"] == "weakened" and "held back" in e["conclusion"]
            for s in states:
                if s["combust"]:
                    assert any("combust" in x and "less visible" in x for x in e["limits"]), e["name"]          # the effect is explained, never only named
                if s["place"] == "difficult":
                    assert any("demanding position" in x and "testing stretch" in x for x in e["limits"]), e["name"]
            assert "powerful" not in " ".join(e["in_chart"] + e["in_life"] + [e["conclusion"]]).lower()
    assert tiers == {"well supported", "qualified", "weakened"}


def test_INT_005_the_synthesis_treats_a_shared_planet_as_one_strength():
    found = 0
    for b in BUNDLES + _random_bundles(40, seed=11):
        y = interpret.build(b, NOW)["yogas"]
        use = {}
        for e in y["established"]:
            for p in e["planets"]:
                use.setdefault(p, []).append(e["name"])
        text = " ".join(y["synthesis"])
        for p, names in use.items():
            if len(names) > 1:
                found += 1
                line = next(s for s in y["synthesis"] if s.lstrip("The ").startswith(p + " takes part in") or s.startswith(("The " + p, p)) and "takes part in" in s)
                assert all(n in line for n in names) and "not separate strengths to be added up" in line
                for e in y["established"]:
                    if p in e["planets"]:
                        assert "same planetary strength seen from another side" in e["conclusion"]
        if y["established"]:
            assert text.startswith(f"{len(y['established'])} combination") and "Taken as a whole" in y["synthesis"][-1]
        else:
            assert "None of the combinations tested is fully formed" in text and "common" in text
    assert found >= 5


@pytest.mark.parametrize("i", range(len(BIRTHS)))
def test_INT_006_partly_formed_and_unevaluated_yogas_say_what_is_missing(i):
    b, y = BUNDLES[i], FULL[i]["yogas"]
    audit = guide.yoga_audit(b)
    assert [x["name"] for x in y["partial"]] == [a["name"] for a in audit if a["status"] == guide.PARTIAL]
    for x in y["partial"]:
        assert ("Not met: " in x["text"] or len(x["text"]) > 80) and "not counted as an established yoga" in x["text"]
    assert [x["name"] for x in y["not_evaluated"]] == [a["name"] for a in audit if a["status"] == guide.NOT_EVALUATED]
    for x in y["not_evaluated"]:
        assert "has not been evaluated, which is different from being absent" in x["text"]
    assert not {e["name"] for e in y["established"]} & set(y["not_established"])


@pytest.mark.parametrize("i", range(3))
def test_INT_007_life_areas_answer_their_own_question(i):
    b, f = BUNDLES[i], FULL[i]
    c = b["analysis"]
    career = " ".join(f["areas"]["career"]["interpretation"])
    assert "The planet in charge of your work is" in career and consult.WORK_BY_PLANET[c["houses"]["10"]["lord"]] in career
    wealth = " ".join(f["areas"]["wealth"]["interpretation"])
    assert "What you keep, from the 2nd house" in wealth and "What you earn, from the 11th" in wealth and "What goes out, from the 12th" in wealth
    marriage = " ".join(f["areas"]["marriage"]["interpretation"])
    assert f"The 7th house falls in {c['houses']['7']['sign']}" in marriage and "In the Navamsa, the chart read for marriage" in marriage
    parents = " ".join(f["areas"]["parents"]["interpretation"])
    assert "Mother and father are read apart" in parents and f"The Moon is in your {synthesis._o(c['planets']['Moon']['house'])} house" in parents
    texts = [" ".join(sum((a[k] for k in AREA_KEYS), [])) for a in f["areas"].values()]
    assert len(set(texts)) == 15                                                    # no two areas share a reading
    for a in f["areas"].values():
        assert a["everyday"][-1].startswith("These are illustrations") and len(a["everyday"]) >= 2
        assert any(re.search(r"\b(19|20)\d\d\b", t) for t in a["timing"]) or "No Antardasha in the next eight years" in " ".join(a["timing"])


def test_INT_008_different_charts_give_different_readings_of_the_same_area():
    for key in consult.AREAS:
        seen = {" ".join(f["areas"][key]["interpretation"] + f["areas"][key]["strengths"] + f["areas"][key]["challenges"]) for f in FULL}
        assert len(seen) == len(FULL), key
    assert len({" ".join(f["overview"]["points"]) for f in FULL}) == len(FULL)


def _body(i):
    d, t, la, lo, tz = BIRTHS[i]
    return {"birth_date": d.isoformat(), "birth_time": t.strftime("%H:%M"), "latitude": la, "longitude": lo, "place_name": "Test place", "timezone_id": tz}


@pytest.mark.parametrize("i", range(3))
def test_INT_009_website_ask_and_both_reports_say_the_same_thing(i):
    b, f = BUNDLES[i], FULL[i]
    chart = client.post("/v1/chart", json=_body(i)).json()
    live = interpret.build(build_bundle(BirthInput(*BIRTHS[i][:4], "Test place", BIRTHS[i][4], None)))        # the API reads today's date
    assert chart["interpretation"]["version"] == interpret.VERSION and not [k for k in chart if k.startswith("_")]
    assert [e["rule_id"] for e in chart["interpretation"]["yogas"]["established"]] == [e["rule_id"] for e in f["yogas"]["established"]]
    assert [e["status"] for e in chart["interpretation"]["yogas"]["established"]] == [e["status"] for e in live["yogas"]["established"]]
    for key in ("career", "marriage", "wealth"):
        page = client.post("/v1/area", json={**_body(i), "area": key}).json()
        assert page["main"]["category"] == f["areas"][key]["category"] and page["main"]["interpretation"] == live["areas"][key]["interpretation"]
        assert [x["heading"] for x in page["plain_answer"]] == ["What this area represents"] + [h for h, _ in consult.AREA_PARTS] + ["Overall assessment"]
    said = consult.ask(b, "Which yogas are most important in my chart?", now=NOW)
    flat = " ".join(p for blk in said["plain_answer"] for p in blk["points"])
    essential, full = _pdf(b, "essential"), _pdf(b, "comprehensive")
    for e in f["yogas"]["established"]:
        first = _squash(e["conclusion"].split(". ")[0])
        assert e["conclusion"] in flat and first in full, e["name"]
        assert f"{e['name']}. {e['status']}" in [blk["heading"] for blk in said["plain_answer"]]
        assert _squash(f"{e['name']} · {e['status']}").upper() in full.upper()
    lead = f["yogas"]["established"][0]
    assert said["direct_answer"].startswith(lead["name"] + " matters most") and _squash(lead["conclusion"].split(". ")[0]) in essential
    for pt in f["overview"]["points"][:2]:
        assert _squash(pt) in essential and _squash(pt) in full
    over = consult.ask(b, "Give me my full reading", now=NOW)
    assert over["plain_answer"][0]["points"] == f["overview"]["points"] and over["plain_answer"][-1]["points"] == f["yogas"]["synthesis"]
    for key, a in f["areas"].items():
        assert _squash(a["overall"]) in full and _squash(a["overall"]) in essential, key
        assert _squash(a["interpretation"][0][:90]) in full, key
    told = consult.ask(b, "Tell me about my career", now=NOW)
    assert next(x for x in told["plain_answer"] if x["heading"] == "Strengths and opportunities")["points"] == f["areas"]["career"]["strengths"]


@pytest.mark.parametrize("i", range(3))
def test_INT_010_warnings_are_said_once_and_not_under_every_reading(i):
    b = BUNDLES[i]
    shown = []
    for q in ("Tell me about my career", "Tell me about marriage", "Which yogas are in my chart?", "Give me my full reading", "How is my wealth?"):
        a = consult.ask(b, q, now=NOW)
        shown.append(" ".join([a["direct_answer"]] + [p for blk in a["plain_answer"] for p in blk["points"]] + [x for s in a.get("sections", []) for x in s["items"] if s["title"] != "Traditional rules and sources"]))
    f = FULL[i]
    shown.append(str(f["yogas"]) + str(f["overview"]) + " ".join(" ".join(sum((a[k] for k in AREA_KEYS), [])) for a in f["areas"].values()))
    for text in shown:
        for phrase in REPEATED:
            assert phrase not in text.lower(), phrase
    for kind in ("essential", "comprehensive"):
        text = _pdf(b, kind).lower()
        for phrase in REPEATED:
            assert phrase not in text, (kind, phrase)
        assert text.count("have not been reviewed by a practicing astrologer") == 1 and text.count("not scientifically established") <= 2
    assert "Methodology" in f["yogas"]["note"] and len(f["yogas"]["note"]) < 200


def test_INT_011_a_follow_up_keeps_the_subject_already_under_discussion():
    b = BUNDLES[1]
    nxt = [u for u in consult.upcoming(b["dasha"], NOW, 25.0) if not u["is_current"]][0]
    plain = consult.ask(b, "What about the next period?", now=NOW)
    assert plain["topic"] == "dasha" and nxt["antardasha"] in plain["direct_answer"] and "comes" in plain["direct_answer"]
    career = consult.ask(b, "What about the next period?", context_topic="career", now=NOW)
    assert career["topic"] == "career" and career["title"] == "Career, Profession & Purpose in the next period"
    assert "For Career, Profession & Purpose, which you were asking about" in " ".join(career["plain_answer"][0]["points"])
    yogas = consult.ask(b, "And the next period?", context_topic="yogas", now=NOW)
    assert yogas["topic"] == "yogas" and "your established yogas" in " ".join(yogas["plain_answer"][0]["points"]).lower() or "Among your yogas" in " ".join(yogas["plain_answer"][0]["points"])
    assert consult.ask(b, "What about the next period for marriage?", now=NOW)["topic"] == "marriage"          # a named subject still wins


def test_INT_012_the_three_ways_of_explaining_agree():
    b, f = BUNDLES[0], FULL[0]
    main = consult.ask(b, "Which yogas are in my chart?", now=NOW)
    simple, tech = modes.explain(b, "yogas", "simple", NOW), modes.explain(b, "yogas", "technical", NOW)
    assert simple["mode_label"] == "Simple explanation" and tech["mode_label"] == "Technical interpretation" and simple["plain_answer"] != tech["plain_answer"]
    for e in f["yogas"]["established"]:
        assert any(blk["heading"] == e["name"] and e["conclusion"].split(" Note that")[0] in blk["points"] for blk in simple["plain_answer"])
        assert any(blk["heading"] == f"{e['name']}. {e['status']}" and blk["points"][0] == "Rule. " + e["reasoning"]["rule"] for blk in tech["plain_answer"])
        assert any(blk["heading"] == f"{e['name']}. {e['status']}" for blk in main["plain_answer"])
    s_text = " ".join(p for blk in simple["plain_answer"] for p in blk["points"])
    assert "Rule." not in s_text and "Met." not in s_text
    area = modes.explain(b, "career", "simple", NOW)
    assert f["areas"]["career"]["overall"] in " ".join(p for blk in area["plain_answer"] for p in blk["points"])


def test_INT_013_same_chart_same_interpretation_and_plain_careful_wording():
    again = interpret.build(_bundle(0), NOW)
    assert again == FULL[0] and again is not FULL[0]
    for b in _random_bundles(40, seed=23):
        f = interpret.build(b, NOW)
        text = " ".join(f["overview"]["points"] + f["yogas"]["synthesis"]
                        + [x for e in f["yogas"]["established"] for k in ("in_chart", "in_life", "strengthens", "limits", "timing") for x in e[k]] + [e["conclusion"] for e in f["yogas"]["established"]]
                        + [x for a in f["areas"].values() for k in AREA_KEYS for x in a[k]])
        for phrase in OVERSOLD + REPEATED:
            assert phrase not in text.lower(), phrase
        assert "  " not in text and ".." not in text and " ." not in text and " ," not in text and "None" not in text.replace("None of", "") and "{" not in text
        assert not re.search(r"\b(a|the) (a|the)\b|\bis are\b|\band and\b|\bto to\b|, \.", text), re.search(r"\b(a|the) (a|the)\b|\bis are\b|\band and\b|\bto to\b|, \.", text)
        for s in re.split(r"(?<=[.?]) ", text):
            assert s[:1].isupper() or s[:1].isdigit(), s
