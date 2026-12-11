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
    assert set(f["areas"]) == set(consult.AREAS) and len(f["areas"]) == 15 and f["stage"] in ("young", "adult") and f["age"] >= 18
    for key, a in f["areas"].items():
        assert a["interpretation"][0] == a["assessment"] and len(a["interpretation"]) >= 2 and a["everyday"], key
        for part in AREA_KEYS:                                                     # a part may be empty. It is never padded
            assert all(isinstance(p, str) and p.strip() and p.strip()[-1] in ".?" for p in a[part]), (key, part)
        assert a["takeaway"].startswith(a["overall"]) and a["category"] in interpret.ORDER
        assert a["reasoning"][0]["heading"] == "How the chart is read here" and a["reasoning"][0]["points"]
    o = f["overview"]
    assert o["title"] == "Understanding your horoscope"
    assert [x["heading"] for x in o["sections"]] == ["Your overall nature", "Your natural strengths", "What may require greater effort", "What makes your chart distinctive", "Your current life chapter"]
    assert all(x["points"] for x in o["sections"]) and consult.SIGN_TRAITS[BUNDLES[i]["analysis"]["lagna"]["sign"]] in o["points"][0]
    assert [x["heading"] for x in f["periods"]["sections"]] == ["Your current major period", "Your current sub period", "What this combination means", "What to pay attention to", "Upcoming transition"]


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
                    assert any(("combust" in x and "less visible" in x) or x.startswith("The same condition") for x in e["limits"]), e["name"]          # the effect is explained, never only named
                if s["place"] == "difficult":
                    assert any(("demanding position" in x and "testing stretch" in x) or x.startswith("The same condition") for x in e["limits"]), e["name"]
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
    from jyotisha import personal
    assert personal.APTITUDE[c["houses"]["10"]["lord"]] in career and "You do your best work by" in career
    assert ("fields worth naming" in career) == (consult.WORK_BY_PLANET[c["houses"]["10"]["lord"]] in career)          # specific fields only when several factors agree
    wealth = " ".join(f["areas"]["wealth"]["interpretation"])
    assert ("arning" in wealth or "keeping money" in wealth) and "Income tends to reach you" in wealth and "Money tends to go out on" in wealth       # income, savings and outgoings apart
    marriage = " ".join(f["areas"]["marriage"]["interpretation"])
    assert consult.SIGN_TRAITS[c["houses"]["7"]["sign"]] in marriage
    assert ("fairly clear picture of a partner" in marriage) != ("does not give enough agreeing evidence" in marriage)      # a partner is described only on converging evidence
    parents = " ".join(f["areas"]["parents"]["interpretation"])
    assert "Your relationship with your mother is" in parents and "Your relationship with your father is" in parents
    assert "You are likely to learn best" in " ".join(f["areas"]["education"]["interpretation"]) and "medical advice" in f["areas"]["health"]["takeaway"]
    texts = [" ".join(a["interpretation"] + a["everyday"] + [a["overall"]]) for a in f["areas"].values()]
    assert len(set(texts)) == 15                                                    # no two areas share a reading
    firsts = [a["assessment"] for a in f["areas"].values()]
    assert len(set(firsts)) == 15
    for a in f["areas"].values():
        lead = {"prominent": "This area is prominent in your life now.", "some": "Your current period has some influence here", "none": "Your current period does not especially emphasize this area."}[a["now"]["level"]]
        assert a["timing"][0].startswith(lead) and all(re.search(r"\b(19|20)\d\d\b", t) for t in a["timing"][1:])      # the detail agrees with the overview label, and later periods carry dates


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
    assert chart["interpretation"]["overview"]["sections"] == live["overview"]["sections"] and chart["interpretation"]["periods"]["sections"] == live["periods"]["sections"]
    for key in ("career", "marriage", "wealth"):
        page = client.post("/v1/area", json={**_body(i), "area": key}).json()
        assert page["main"]["category"] == f["areas"][key]["category"] and page["main"]["interpretation"] == live["areas"][key]["interpretation"]
        heads = [x["heading"] for x in page["plain_answer"]]
        assert heads[0] == "What this area represents" and heads[-1] == "Overall assessment" and set(heads[1:-1]) <= {h for h, _ in consult.AREA_PARTS}
    said = consult.ask(b, "Which yogas are most important in my chart?", now=NOW)
    flat = " ".join(p for blk in said["plain_answer"] for p in blk["points"])
    essential, full = _pdf(b, "essential"), _pdf(b, "comprehensive")
    for e in f["yogas"]["established"]:
        assert e["conclusion"] in flat and _squash(e["conclusion"].split(". ")[0]) in full, e["name"]
        assert f"{e['name']}. {e['status']}" in [blk["heading"] for blk in said["plain_answer"]]
        assert _squash(f"{e['name']} · {e['status']}").upper() in full.upper()
    assert said["direct_answer"].startswith(f["yogas"]["established"][0]["name"] + " matters most")
    for pt in f["overview"]["points"]:                                              # one reading of the whole chart, in both reports
        assert _squash(pt) in essential and _squash(pt) in full, pt
    for sec in f["periods"]["sections"]:
        for pt in sec["points"]:
            assert _squash(pt) in essential and _squash(pt) in full, pt
    over = consult.ask(b, "Give me my full reading", now=NOW)
    assert over["plain_answer"][:5] == f["overview"]["sections"] and over["plain_answer"][-1]["points"] == f["yogas"]["synthesis"]
    dasha = consult.ask(b, "What is my current dasha?", now=NOW)
    assert dasha["plain_answer"][:5] == [x for x in f["periods"]["sections"] if x["points"]]
    for key, a in f["areas"].items():
        assert _squash(a["assessment"]) in essential and _squash(a["assessment"]) in full, key
        assert _squash(a["overall"]) in full and over["plain_answer"][5 + list(f["areas"]).index(key)]["points"][0] == a["overall"], key
    told = consult.ask(b, "Tell me about my career", now=NOW)
    assert told["direct_answer"] == f["areas"]["career"]["assessment"] + " " + f["areas"]["career"]["overall"]
    assert next(x for x in told["plain_answer"] if x["heading"] == "What your chart says")["points"] == f["areas"]["career"]["interpretation"]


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


# ---------- Personal reading (version 0.11.0) ----------

HOUSE_NO = re.compile(r"\b\d{1,2}(?:st|nd|rd|th) (?:house|lord)\b")
SIGN = re.compile(r"\b(Mesha|Vrishabha|Mithuna|Karka|Simha|Kanya|Tula|Vrishchika|Dhanu|Makara|Kumbha|Meena)\b")
PLANET = re.compile(r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu)\b")
GENERIC = ("can bring both", "ups and downs", "run in streaks", "both joy and", "wins and frustrations", "in equal measure", "good and bad")


def _default_text(f):
    """Everything a reader sees before opening any technical detail."""
    parts = list(f["overview"]["points"]) + [p for s in f["periods"]["sections"] for p in s["points"]]
    for a in f["areas"].values():
        parts += a["interpretation"] + a["strengths"] + a["challenges"] + a["everyday"] + [a["overall"]]
    return parts


def test_PER_001_the_default_reading_gives_meaning_and_not_placements():
    for b in BUNDLES + _random_bundles(40, seed=31):
        f = interpret.build(b, NOW)
        text = " ".join(_default_text(f))
        assert not HOUSE_NO.search(text) and not SIGN.search(text) and "°" not in text, (HOUSE_NO.search(text) or SIGN.search(text))
        areas = " ".join(p for a in f["areas"].values() for p in a["interpretation"] + a["strengths"] + a["challenges"] + a["everyday"] + [a["overall"]])
        assert not PLANET.search(areas), PLANET.search(areas)                       # planets are named in the reasoning, in timing and in the period names only
        for phrase in GENERIC:
            assert phrase not in text.lower(), phrase
        for a in f["areas"].values():                                              # the evidence is still there, one level down
            why = " ".join(a["reasoning"][0]["points"])
            assert HOUSE_NO.search(why) and PLANET.search(why), a["key"]
        for name, said in f["planets"].items():
            assert said and not HOUSE_NO.search(said) and not SIGN.search(said), name


def _born(y, m=6, d=15):
    return build_bundle(BirthInput(date(y, m, d), time(12, 0), 13.0827, 80.2707, "Test place", "Asia/Kolkata", None), now=NOW)


def test_PER_002_the_reading_is_shaped_by_age_from_the_first_sentence():
    teen, adult, elder = (interpret.build(_born(y), NOW) for y in (2013, 1985, 1950))
    assert (teen["age"], teen["stage"]) == (13, "teen") and adult["stage"] == "adult" and elder["stage"] == "elder"
    t = teen["areas"]
    assert t["career"]["assessment"].startswith("Your aptitudes lean toward") and "For now this shows in the subjects and activities" in t["career"]["everyday"][0]
    assert t["love"]["assessment"].startswith("At your age this is about friendship") and "friends" in t["love"]["interpretation"][1]
    assert t["marriage"]["assessment"].startswith("Partnership is a long term theme for you, well in the future.") and t["children"]["assessment"].startswith("This is a theme for much later in life.")
    assert t["wealth"]["assessment"].startswith("Money is mostly a matter for adult life.")
    assert t["marriage"]["timing"] == ["This belongs to later life, so no timing is given at this stage."] and t["marriage"]["overall"].startswith("Nothing here needs attention now")
    for key in ("marriage", "children", "wealth"):
        assert t[key]["strengths"] == [] and t[key]["challenges"] == [], key          # nothing is claimed about adult matters
    young = " ".join(p for k in ("career", "love", "marriage", "children", "wealth") for part in ("interpretation", "strengths", "challenges", "everyday") for p in t[k][part] + [t[k]["overall"]])
    for adult_word in ("line of work", "At work", "partner your chart", "picture of a partner", "spouse", "Income tends", "employ", "romance", "courtship", "fields worth naming"):
        assert adult_word not in young, adult_word
    shown = " ".join(teen["overview"]["sections"][1]["points"] + teen["overview"]["sections"][2]["points"])
    for label in ("Marriage & Partnership", "Children & Progeny", "Career, Profession & Purpose", "Wealth, Income"):
        assert label not in shown, label
    per = " ".join(p for s in teen["periods"]["sections"][:4] for p in s["points"])
    assert "At 13, it falls in your school years" in per and "Marriage" not in per and "Career" not in per and "money" not in per and "income" not in per
    assert not adult["areas"]["career"]["assessment"].startswith("Your aptitudes lean") and "main working and family years" in " ".join(adult["periods"]["sections"][0]["points"])
    assert "consolidating and passing things on" in " ".join(elder["periods"]["sections"][0]["points"])


def test_PER_008_overall_nature_rests_on_patterns_that_several_factors_agree_on():
    from jyotisha import personal
    seen, counts = set(), []
    for b in BUNDLES + _random_bundles(120, seed=41):
        found = personal.patterns(b["analysis"])
        counts.append(len(found))
        nature = interpret.build(b, NOW)["overview"]["sections"][0]["points"]
        for x in found[:3]:
            assert x["text"] in nature and x["evidence"] and x["evidence"] not in " ".join(nature)       # the pattern is printed, its evidence is kept behind it
            assert not PLANET.search(x["text"]) and not HOUSE_NO.search(x["text"])
            seen.add(x["text"])
    assert len(seen) >= 12 and sum(1 for n in counts if n >= 1) / len(counts) > 0.9
    assert len({tuple(x["text"] for x in personal.patterns(b["analysis"])) for b in BUNDLES}) >= 4      # different people, different patterns


def test_PER_009_a_period_is_tied_to_an_area_only_through_its_houses_and_abstract_lines_are_gone():
    abstract = ("A dependable base.", "by a longer road", "The pull inward is felt most around", "Your inner life is steady and private", "Results can be slower to show")
    for b in BUNDLES + _random_bundles(30, seed=43):
        f = interpret.build(b, NOW)
        c = b["analysis"]
        run = consult.running(b["dasha"], NOW)
        text = " ".join(_default_text(f))
        for phrase in abstract:
            assert phrase not in text, phrase
        live = [a for a in f["areas"].values() if a["primary_now"]]
        for a in live:
            houses = consult.AREAS[a["key"]]["houses"]
            tied = {c["houses"][str(h)]["lord"] for h in houses} | {o for h in houses for o in c["houses"][str(h)]["occupants"]}
            assert run["mahadasha"]["lord"] in tied or run["antardasha"]["lord"] in tied, a["key"]
        attention = f["periods"]["sections"][3]["points"][0]
        assert attention.count("&") <= 3 and len(live) <= 8                             # at most three areas are named as directly in play
    y = FULL[0]["yogas"]["established"]
    lines = [x for e in y for x in e["strengthens"] + e["limits"] if not x.startswith("The same condition")]
    assert len(lines) == len(set(lines)) and any(x.startswith("The same condition") for e in y for x in e["strengthens"] + e["limits"])


def test_PER_003_every_lordship_a_yoga_reading_states_is_the_charts_own():
    lords = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
    names = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena"]
    seen, forms = set(), 0
    for b in _random_bundles(300, seed=3):
        c = b["analysis"]
        lag = names.index(c["lagna"]["sign"])
        for h in range(1, 13):
            assert c["houses"][str(h)]["lord"] == lords[(lag + h - 1) % 12]          # worked out here independently of the engine
        for e in interpret.build(b, NOW)["yogas"]["established"]:
            text = " ".join(e["in_chart"])
            for house, planet in re.findall(r"The lord of the (\d+)th house, (\w+),", text):
                forms += 1
                seen.add(c["lagna"]["sign"])
                assert planet == lords[(lag + int(house) - 1) % 12], (c["lagna"]["sign"], house, planet)
                assert c["planets"][planet]["house"] in (6, 8, 12)
            if c["lagna"]["sign"] == "Meena":
                assert "The lord of the 12th house, Sun" not in text and "The lord of the 8th house, Sun" not in text      # the reported error. For Meena the Sun rules the 6th
    assert forms >= 100 and len(seen) == 12


def test_PER_004_different_people_get_different_readings_and_nothing_is_said_twice():
    for f in FULL:
        firsts = [p for a in f["areas"].values() for p in a["interpretation"]]
        assert len(firsts) == len(set(firsts))                                      # within one chart no observation is repeated across areas
    for key in consult.AREAS:
        assert len({" ".join(f["areas"][key]["interpretation"]) for f in FULL}) >= 4, key
    a, b = (set(_default_text(f)) for f in FULL[:2])
    assert len(a & b) / len(a) < 0.35                                               # two different charts share few whole sentences
    assert len({" ".join(f["overview"]["sections"][0]["points"]) for f in FULL}) == len(FULL)
    assert len({" ".join(p for s in f["periods"]["sections"] for p in s["points"]) for f in FULL}) == len(FULL)


def test_PER_005_a_new_engine_version_is_never_served_from_an_old_copy(monkeypatch):
    b = _bundle(0)
    first = interpret.build(b, NOW)
    assert interpret.build(b, NOW) is first
    monkeypatch.setattr(interpret, "VERSION", "test")
    second = interpret.build(b, NOW)
    assert second is not first and second["version"] == "test" and all(a["version"] == "test" for a in second["areas"].values())
    later = interpret.build(b, datetime(2027, 6, 1, tzinfo=timezone.utc))
    assert later is not second and later["as_of"] == "2027-06-01"


def test_PER_006_a_missing_divisional_chart_gives_no_claim_from_it():
    from jyotisha import personal
    b = _bundle(0)
    with_d10 = " ".join(personal._career(b, b["analysis"], False)[1])
    assert "fields worth naming" in with_d10 and personal._varga_strength(b, 10, "Mercury") >= 1
    bare = {**b, "vargas": {k: v for k, v in b["vargas"].items() if k != "10"}}
    assert personal._varga_strength(bare, 10, "Mercury") == 0
    without = " ".join(personal._career(bare, b["analysis"], False)[1])
    assert "finer chart" not in without and "fields worth naming" not in without      # without the career chart the factors no longer agree, so no field is named


def test_PER_007_the_essential_report_is_mostly_personal_reading():
    for i in range(3):
        pages = [_squash(p.extract_text()) for p in pypdf.PdfReader(io.BytesIO(build_pdf(BUNDLES[i], NOW, "essential"))).pages]
        assert len(pages) in (4, 5)
        body = " ".join(pages[1:])
        assert not HOUSE_NO.search(body) and "°" not in body and "Nakshatra" not in body
        words = len(body.split())
        personal = sum(len(_squash(p).split()) for p in _default_text(FULL[i]) if _squash(p) in body)
        assert personal / words > 0.6, (personal, words)                             # most of what follows page 1 is interpretation of the person
        for phrase in GENERIC:
            assert phrase not in body.lower(), phrase


# ---------- Life area status. Overall indication and current period influence (version 0.12.2) ----------

def test_NOW_001_current_influence_needs_a_direct_link_and_never_marks_everything():
    prominent, some = [], []
    for b in BUNDLES + _random_bundles(120, seed=17):
        c = b["analysis"]
        run = consult.running(b["dasha"], NOW)
        md, ad = run["mahadasha"]["lord"], run["antardasha"]["lord"]
        levels = []
        for key, a in consult.AREAS.items():
            inf = consult.current_influence(b, key, NOW)
            levels.append(inf["level"])
            own, rest = a["houses"][0], a["houses"][1:]
            touch = lambda lord: set(c["planets"][lord].get("owns_houses") or []) | {c["planets"][lord]["house"]}
            score = 0.0                                                             # recomputed here from the rule as documented
            for lord, w_own, w_other in ((ad, 3.0, 1.5), (md, 2.0, 1.0)):
                score += w_own if own in touch(lord) else w_other if set(rest) & touch(lord) else 0
            want = "prominent" if score >= 3 else "some" if score >= 1.5 else "none"
            if interpret.build(b, NOW)["age"] < 18 and key in ("marriage", "children", "wealth"):
                want = "none"                                                       # adult matters are not called current for a young person
            assert inf["score"] == score and inf["level"] == want and inf["label"] == consult.NOW_LABEL[want], key
            if inf["level"] == "none":
                assert inf["why"] == "" and inf["until"] is None
            else:
                assert inf["why"] and not PLANET.search(inf["why"]) and not HOUSE_NO.search(inf["why"]) and re.search(r"\b20\d\d\b", inf["why"])      # said in ordinary words
            if not (set(a["houses"]) & (touch(md) | touch(ad))):
                assert inf["level"] == "none", key                                  # a significator or an aspect alone never makes an area current
        prominent.append(levels.count("prominent"))
        some.append(levels.count("some"))
        assert levels.count("none") >= 3                                            # never everything at once
    assert sum(15 - p - q for p, q in zip(prominent, some)) / len(prominent) >= 8      # on average most areas carry no timing label
    assert max(prominent) <= 8 and sum(prominent) / len(prominent) < 4.5 and len(set(prominent)) >= 4      # it differs from chart to chart
    assert sum(1 for p in prominent if p == 0) < len(prominent) / 4


def test_NOW_002_overall_indication_and_current_influence_are_separate_and_agree_everywhere():
    for i in range(3):
        b, f = BUNDLES[i], FULL[i]
        summary = {a["key"]: a for a in consult.areas_summary(b, NOW)}
        assert summary["timing"]["now"]["level"] == "none" and summary["timing"]["active_now"] is False
        pairs = set()
        for key, a in f["areas"].items():
            s = summary[key]
            assert s["now"] == a["now"] == consult.current_influence(b, key, NOW) and s["active_now"] == (a["now"]["level"] == "prominent")
            assert s["rating"] == a["rating"]                                       # the overall label is untouched by timing
            pairs.add((a["category"], a["now"]["level"]))
            told = consult.ask(b, "Tell me about " + a["label"], now=NOW)
            timing = next((x["points"] for x in told["plain_answer"] if x["heading"] == "Timing"), [])
            assert timing and timing[0] == a["timing"][0]
        assert len({lvl for _, lvl in pairs}) >= 2 and len({cat for cat, _ in pairs}) >= 2
        named = [a["label"] for a in sorted(f["areas"].values(), key=lambda a: -a["now"]["score"]) if a["now"]["level"] == "prominent"][:3]
        attention = f["periods"]["sections"][3]["points"][0] if named else ""
        for label in named:
            assert label in attention, label
        when = consult.ask(b, "What is running now and when do things change?", now=NOW)
        full = _pdf(b, "comprehensive")
        for key, a in f["areas"].items():
            assert _squash(a["timing"][0]) in full, key                              # the report states the same timing conclusion
    teen = _born(2013)
    for key in ("marriage", "children", "wealth"):
        assert consult.current_influence(teen, key, NOW)["level"] == "none"
