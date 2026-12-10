"""The sixteen life areas after the rebuild. Three part reading, weighed label, optional reasoning. Invented births only."""
import io
import random
import re
from datetime import date, datetime, time, timezone

import pypdf
import pytest
from fastapi.testclient import TestClient

from jyotisha import api, consult, synthesis
from jyotisha.api import BirthInput, build_bundle
from jyotisha.report import build_pdf

client = TestClient(api.app)
NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)
BIRTHS = [(date(1990, 1, 15), time(6, 30), 12.9716, 77.5946, "Asia/Kolkata"), (date(1975, 6, 15), time(12, 0), 13.0827, 80.2707, "Asia/Kolkata"),
          (date(1985, 3, 2), time(9, 15), 40.7128, -74.0060, "America/New_York")]
BUNDLES = [build_bundle(BirthInput(d, t, la, lo, "Test place", tz, None), now=NOW) for d, t, la, lo, tz in BIRTHS]
ALLOWED = ["Houses and their lords", "Planetary placements and conditions", "Supporting and qualifying influences", "Divisional chart evidence", "Dasha timing", "Traditional rules and sources"]
BANNED = ("Tradition expects", "tradition expects", "Tradition suggests", "tradition would read", "Tradition reads", "tradition reads", "Traditionally, this placement",
          "The chart would be read as", "Tradition would", "Overall, tradition")
JARGON = re.compile(r"\b(bhava|dispositor|kendra|trikona|dusthana|upachaya|karaka|drishti|graha|Lagna)\b")


def _o(n):
    return synthesis._o(n)


@pytest.mark.parametrize("i", range(3))
@pytest.mark.parametrize("key", list(consult.AREAS))
def test_LIFE_001_each_area_has_three_parts_built_from_this_chart(i, key):
    b = BUNDLES[i]
    c = b["analysis"]
    m = consult.area_main(b, key, now=NOW)
    assert m["represents"] and len(m["suggests"]) >= 2 and m["takeaway"]
    assert m["rating"] in consult.RATING.values() and m["rating"] != "Insufficient evidence for a firm assessment"
    main = " ".join(m["suggests"]) + " " + m["takeaway"] + " " + m["represents"]
    assert not JARGON.search(main), JARGON.search(main)
    assert not any(x in main for x in BANNED)
    assert m["takeaway"] not in m["suggests"] and m["suggests"][-1].startswith("Taken together")
    # The opening sentence is about the lord of this area's house, in the house it really occupies.
    h = consult.AREAS[key]["houses"][0]
    lord = c["houses"][str(h)]["lord"]
    lh = c["planets"][lord]["house"]
    first = m["suggests"][0]
    assert first.startswith((lord, "The " + lord)) and f"governing your {_o(h)} house" in first
    assert ("that same house" in first) if lh == h else (f"placed in the {_o(lh)} house" in first)
    # Combustion and debilitation are stated only for planets that have them.
    for sent in re.split(r"(?<=\.) ", " ".join(m["suggests"])):
        who = re.match(r"(?:However, )?(?:The )?(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn) is (?:close to the Sun|in \w+, the sign where it is weakest)", sent)
        if who:
            e = c["planets"][who.group(1)]
            assert (e.get("combust") or {}).get("is_combust") if "close to the Sun" in sent else e["dignity"]["strength"] == -3, sent
    heads = [x["heading"] for x in m["reasoning"]]
    assert heads == [x for x in ALLOWED if x in heads] and all(x["points"] for x in m["reasoning"])
    deep = " ".join(p for x in m["reasoning"] for p in x["points"])
    e = c["planets"][lord]
    assert f"Its lord {lord} is at" in deep and e["sign"] in deep and e["dignity"]["status"] in deep
    for part in m["reasoning"][:4]:                                                        # a fact sits in one part only
        for p in part["points"]:
            assert sum(p in other["points"] for other in m["reasoning"]) == 1


@pytest.mark.parametrize("i", range(3))
def test_LIFE_002_areas_that_share_planets_still_read_differently(i):
    b = BUNDLES[i]
    mains = {k: consult.area_main(b, k, now=NOW) for k in consult.AREAS}
    seen = {}
    for k, m in mains.items():
        for s in m["suggests"] + [m["takeaway"], m["represents"]]:
            assert s not in seen, (k, seen.get(s), s[:90])                                 # no sentence is reused across areas
            seen[s] = k
    for a, bb in (("marriage", "love"), ("children", "education"), ("wealth", "career"), ("parents", "home"), ("friends", "courage"), ("fortune", "spirituality")):
        assert synthesis.FOCUS[a] != synthesis.FOCUS[bb] and synthesis.FOCUS[a] in " ".join(mains[a]["suggests"]) and synthesis.FOCUS[bb] in " ".join(mains[bb]["suggests"])


def test_LIFE_003_the_label_is_weighed_and_cautious():
    rng = random.Random(5)
    seen = set()
    for _ in range(40):
        b = build_bundle(BirthInput(date(rng.randint(1945, 2012), rng.randint(1, 12), rng.randint(1, 28)), time(rng.randint(0, 23), rng.randint(0, 59)),
                                    rng.uniform(-35, 55), rng.uniform(-120, 140), "", "UTC", None), now=NOW)
        for key, a in consult.AREAS.items():
            r = consult.area_reading(b, key, NOW)
            s = r["synthesis"]
            seen.add(r["category"])
            assert r["category"] == s["category"] != "Insufficient evidence"
            if s["lord"] in ("weak", "qualified"):
                assert r["category"] != "Strong traditional support"                       # a good house never makes up for a weakened lord
            if s["lord"] == "firm":
                assert r["category"] != "Limited traditional support"                      # and real strain never erases a sound lord
            if r["category"] == "Strong traditional support":
                assert s["house"] in ("helped", "quiet") and s["karaka"] in ("firm", "moderate", None)
            assert "not counted" in s["basis"] and not re.search(r"\d+ (supporting|opposing) factor", s["basis"])
    assert len(seen) == 4                                                                  # all four labels are reachable


@pytest.mark.parametrize("i", range(3))
def test_LIFE_004_website_and_reports_say_the_same_thing(i):
    b = BUNDLES[i]
    squash = lambda t: re.sub(r"\s+", " ", t)
    full = squash(" ".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(build_pdf(b, NOW, "comprehensive"))).pages))
    brief = squash(" ".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(build_pdf(b, NOW, "essential"))).pages))
    summary = {a["key"]: a["rating"] for a in consult.areas_summary(b, NOW)}
    for key in consult.AREAS:
        m = consult.area_main(b, key, now=NOW)
        assert summary[key] == m["rating"]
        assert f"{m['label'].upper()} · {m['rating'].upper()}" in full, key
        assert squash(m["takeaway"])[:70] in full and squash(m["suggests"][0])[:120] in full, key
        assert squash(m["takeaway"].split(" Your current planetary period")[0])[:80] in brief, key
    for text in (full, brief):
        assert not any(x in text for x in BANNED) and text.count("These readings reflect traditional Jyotisha interpretations") == 1


def test_WRITE_001_distant_phrasing_is_gone_from_answers_and_methodology_stays():
    questions = ["Tell me about Saturn", "Tell me about the Moon", "What does my current Dasha mean?", "Which yogas are in my chart?", "Give me my full reading",
                 "Tell me about my 7th house", "What do the next 5 years look like?", "Explain my birth chart in simple English", "What does my Nakshatra mean?",
                 "How does my Navamsa compare?", "Life phases and timing", "When is the marriage window and what kind of partner?", "What kind of work suits me?",
                 "Why do some factors disagree about career?", "Explain the rule behind my wealth reading"] + [a["label"] for a in consult.AREAS.values()]

    def walk(o):
        if isinstance(o, str):
            yield o
        elif isinstance(o, dict):
            for v in o.values():
                yield from walk(v)
        elif isinstance(o, list):
            for v in o:
                yield from walk(v)
    for b in BUNDLES:
        for q in questions:
            a = consult.ask(b, q, now=NOW)
            text = " ".join(walk({k: a.get(k) for k in ("direct_answer", "plain_answer", "sections", "reasoning", "main")}))
            assert not any(x in text for x in BANNED), (q, [x for x in BANNED if x in text])
            assert not re.search(r"points to \w+ \w+ to (be|come|take)|points to to ", text), q          # no broken sentence left by the rewrite
            assert a["limitations"] and "not scientifically established" in " ".join(a["limitations"])
    assert "not scientifically established as a predictive method" in consult.GENERAL_NOTE
