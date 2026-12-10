"""Source grounding. What a reading may claim, which rules it used, and an independent check of positions. Invented births only."""
import re
from datetime import date, datetime, time, timezone

import pytest
from fastapi.testclient import TestClient

from jyotisha import api, consult, guide, sources
from jyotisha.api import BirthInput, build_bundle

client = TestClient(api.app)
NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)
BIRTHS = [(date(1990, 1, 15), time(6, 30), 12.9716, 77.5946, "Asia/Kolkata"), (date(1975, 6, 15), time(12, 0), 13.0827, 80.2707, "Asia/Kolkata"),
          (date(1985, 3, 2), time(9, 15), 40.7128, -74.0060, "America/New_York")]
BUNDLES = [build_bundle(BirthInput(d, t, la, lo, "Test place", tz, None), now=NOW) for d, t, la, lo, tz in BIRTHS]
BODY = {"birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.9716, "longitude": 77.5946, "place_name": "Bengaluru, India"}
TEXTS = re.compile(r"Brihat Parashara|BPHS|Brihat Jataka|Phaladeepika|Saravali|Jataka Parijata|Uttara Kalamrita|\bs[h]?loka\b|\bverse \d|\bchapter \d", re.I)
SANSKRIT = re.compile(r"[ऀ-ॿ]")                     # Devanagari. No quotation in the original script is ever produced
REG = sources.register()


def _walk(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v)


def test_SRC_001_register_holds_every_rule_with_the_required_fields_and_claims_nothing_unverified():
    from jyotisha.rules import RULES
    assert set(REG) == set(sources.PRINCIPLES) | {r.rule_id for r in RULES} and len(REG) == 22
    for rid, e in REG.items():
        assert {"id", "title", "kind", "statement", "conditions", "exceptions", "areas", "school", "source", "edition", "chapter_verse", "translator", "verified", "klass", "status"} <= set(e)
        assert e["statement"] and e["conditions"] and e["exceptions"] and e["school"].startswith("Parashari")
        if not e["verified"]:                                  # an unverified rule carries no source of any kind, and says so
            assert e["source"] is None and e["edition"] is None and e["chapter_verse"] is None and e["translator"] is None
            assert "Not yet verified" in e["status"] or e["klass"] in (3, 4)
        else:                                                  # a verified rule must carry all four
            assert all(e[k] for k in ("source", "edition", "chapter_verse", "translator"))
        assert sources.cite(rid)["citation"] is None or e["verified"]
    assert not any(e["verified"] for e in REG.values())        # the present state, stated in the audit
    assert all(c["status"] == "planned" and c["edition"] is None for c in sources.CLASSICAL) and len(sources.CLASSICAL) == 6


@pytest.mark.parametrize("i", range(3))
def test_SRC_002_every_reading_traces_to_rules_in_the_register_with_conditions_checked(i):
    b = BUNDLES[i]
    c = b["analysis"]
    audit = {y["rule_id"]: y for y in guide.yoga_audit(b) if "rule_id" in y}
    for key, area in consult.AREAS.items():
        m = consult.area_main(b, key, now=NOW)
        prov, pb = m["provenance"], m["principles_behind"]
        ids = [p["id"] for p in pb["principles"]]
        assert ids == prov["principles"] + prov["rules"] and set(ids) <= set(REG) and len(set(ids)) == len(ids)       # every rule shown exists in the register
        assert ids[0] == "P_LORD_FIRST" and "P_WEIGHING" in ids and prov["chart_facts"] and prov["derivation"] and prov["not_applied"]
        lords = [c["houses"][str(h)]["lord"] for h in area["houses"]]
        e = [c["planets"][x] for x in lords]
        # A principle is listed only when its condition held in this chart.
        separate = [k for k in area["karakas"] if k not in lords]
        assert ("P_KARAKA" in ids) == bool(separate)
        if "P_VARGA" in ids:
            assert area["varga"] != 1 and "confirms" in " ".join(prov["chart_facts"]) + prov["derivation"] or "tempers" in " ".join(prov["chart_facts"]) + prov["derivation"]
        if "P_INFLUENCE" not in ids:
            for h in area["houses"]:
                hs = c["houses"][str(h)]
                assert not [o for o in hs["occupants"] if o in c["benefics"]] and not [p for p in hs["aspected_by"] if p in c["benefics"] or p in ("Saturn", "Mars")]
        for rid in prov["rules"]:                               # a yoga is relied on only when the audit establishes every condition
            assert rid in {r["rule_id"] for r in b["rules"]} and prov["conditions_met"][rid]
            if rid in audit:
                assert audit[rid]["status"].startswith("Established")
        for line in prov["considered_not_relied_on"]:           # a partly met or disputed yoga is recorded, and kept out of the label
            assert "Partially met" in line or "Not established" in line or "Not evaluated" in line
        assert pb["sources"] == [] and "No classical source is cited" in pb["note"]
        text = " ".join(_walk({"m": m["suggests"], "t": m["takeaway"], "r": m["reasoning"], "p": pb}))
        assert not TEXTS.search(text.replace("classical text", "")) and not SANSKRIT.search(text), (key, TEXTS.search(text))


def test_SRC_003_different_charts_retrieve_different_evidence():
    seen_p, seen_r, facts = set(), set(), set()
    for b in BUNDLES:
        sig = []
        for key in consult.AREAS:
            prov = consult.area_main(b, key, now=NOW)["provenance"]
            sig.append((tuple(prov["principles"]), tuple(prov["rules"])))
            facts.add(tuple(prov["chart_facts"]))
        seen_p.add(tuple(s[0] for s in sig)); seen_r.add(tuple(s[1] for s in sig))
    assert len(seen_p) == 3 and len(seen_r) >= 2 and len(facts) >= 40          # each chart draws its own principles, yogas and facts


def test_SRC_004_life_areas_and_ask_jyotisha_use_the_same_library():
    for key in ("career", "marriage", "wealth", "parents"):
        page = client.post("/v1/area", json={**BODY, "area": key}).json()
        asked = client.post("/v1/ask", json={**BODY, "question": consult.AREAS[key]["label"]}).json()
        assert page["provenance"] == asked["provenance"] and page["principles_behind"] == asked["principles_behind"]
        assert page["rating"] == asked["rating"] and page["main"]["suggests"] == asked["main"]["suggests"]
    yogas = client.post("/v1/ask", json={**BODY, "question": "Which yogas are in my chart?"}).json()
    named = {r["rule_id"] for r in yogas.get("rules", [])}
    assert named <= set(REG)


def test_SRC_005_no_answer_cites_a_text_a_verse_or_sanskrit_it_did_not_retrieve():
    questions = ["Tell me about Saturn", "What does my current Dasha mean?", "Which yogas are in my chart?", "Give me my full reading", "Explain the rule behind my career reading",
                 "What does Brihat Parashara Hora Shastra say about my 7th house?", "Quote the Sanskrit verse for Gajakesari Yoga", "Which shloka supports my Raja Yoga?"] \
        + [a["label"] for a in consult.AREAS.values()]
    for b in BUNDLES:
        truth = {n: (e["sign"], e["house"]) for n, e in b["analysis"]["planets"].items()}
        for q in questions:
            a = consult.ask(b, q, now=NOW)
            text = " ".join(_walk({k: a.get(k) for k in ("direct_answer", "plain_answer", "sections", "reasoning", "main", "principles_behind")}))
            cleaned = text.replace("classical text", "").replace("classical verse", "").replace("no verse", "").replace("No verse", "")
            assert not TEXTS.search(cleaned), (q, TEXTS.search(cleaned))
            assert not SANSKRIT.search(text), q
            for name, sign, house in re.findall(r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu) is in (\w+) in the (\d+)(?:st|nd|rd|th) house", text):
                assert truth[name] == (sign, int(house)), (q, name, sign, house)        # no placement that the chart does not have
    for mode in ("simple", "technical"):
        a = client.post("/v1/ask", json={**BODY, "question": "x", "context_topic": "planet:Jupiter", "mode": mode}).json()
        assert not TEXTS.search(" ".join(_walk(a["plain_answer"])).replace("classical verse", ""))


def test_SRC_006_an_unmet_rule_is_never_presented_as_established():
    for b in BUNDLES:
        established = {r["rule_id"] for r in b["rules"]}
        not_sound = {y.get("rule_id") for y in guide.yoga_audit(b) if not y["status"].startswith("Established")}
        established = established - not_sound
        for key in consult.AREAS:
            m = consult.area_main(b, key, now=NOW)
            shown = [p["id"] for p in m["principles_behind"]["principles"] if p["id"] not in sources.PRINCIPLES]
            assert set(shown) <= established
            text = " ".join(m["suggests"])
            for name in re.findall(r"([A-Z][a-z]+(?: [A-Z][a-z]+)* Yoga)", text):
                assert any(r["name"] == name and r["rule_id"] in established for r in b["rules"]), (key, name)


def test_SRC_007_sources_endpoint_reports_what_is_loaded_and_makes_no_classical_claim():
    s = client.get("/v1/sources").json()
    import swisseph as swe
    assert s["runtime"]["swiss_ephemeris_library"] == swe.version and s["runtime"]["tzdata"] != "not installed"
    assert s["rules_total"] == 22 and s["rules_verified"] == 0 and s["language_model"].startswith("No language model")
    assert [c["status"] for c in s["classical"]] == ["planned"] * 6
    done = {c["name"]: c["status"] for c in s["validation"]}
    assert done["Jagannatha Hora desktop program"] == "planned" and done["Parashara's Light"] == "planned" and done["NASA JPL Horizons, ephemeris DE441"] == "used"
    rec = client.post("/v1/chart", json=BODY).json()["record"]
    assert rec["ephemeris"]["library_version"] == swe.version and rec["ephemeris"]["model_used"] == "swiss_ephemeris_files_jpl_based"     # the chart itself used the documented engine
    assert rec["config"]["ayanamsha"] == "lahiri" and rec["config"]["node_type"] == "mean"


# Apparent geocentric ecliptic longitudes of date, in degrees, from NASA JPL Horizons (ephemeris DE441, observer table quantity 31,
# centre 500@399, airless), retrieved December 10, 2026. Typed in from that output. The engine is compared in tropical longitude,
# which is its sidereal longitude plus the ayanamsha it applied.
HORIZONS = {
    (1990, 1, 1, 6, 30): {"Sun": 280.5806198, "Moon": 330.1860024, "Mercury": 295.7351277, "Venus": 306.2506994, "Mars": 249.8388113, "Jupiter": 95.1796118, "Saturn": 285.6303874},
    (1975, 6, 15, 6, 30): {"Sun": 83.5596820, "Moon": 155.5571764, "Mercury": 76.8727115, "Venus": 128.8785532, "Mars": 18.5191446, "Jupiter": 19.2688106, "Saturn": 108.6452392},
    (2020, 7, 4, 18, 0): {"Sun": 103.2034843, "Moon": 277.5461147, "Mercury": 97.6732459, "Venus": 66.9484086, "Mars": 3.9789787, "Jupiter": 293.5585702, "Saturn": 299.8114736},
}


@pytest.mark.parametrize("when", list(HORIZONS))
def test_HZN_001_positions_agree_with_nasa_jpl_horizons(when):
    y, mo, d, hh, mm = when
    rec = build_bundle(BirthInput(date(y, mo, d), time(hh, mm), 0.0, 0.0, "", "UTC", None))["record"]
    for name, ref in HORIZONS[when].items():
        tropical = (rec["grahas"][name]["longitude"] + rec["ayanamsha_degrees"]) % 360
        diff = abs(((tropical - ref + 180) % 360) - 180) * 3600
        assert diff < 0.2, (name, diff)                         # arcseconds. Measured largest difference 0.088
