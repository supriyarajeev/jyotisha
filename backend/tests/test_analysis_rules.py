"""Chart facts (dignity, combustion, lordship, aspects) and the yoga rule library."""
from datetime import date, time

import pytest

from jyotisha.analysis import analyse, dignity_in_sign
from jyotisha.birth import BirthInput, calculate_birth_identity
from jyotisha.rules import RULES, evaluate
from jyotisha.zodiac import RASHIS

S = {r[1]: i for i, r in enumerate(RASHIS)}
REC = calculate_birth_identity(BirthInput(date(1990, 1, 15), time(6, 30), 12.97194, 77.59369, "Bengaluru"))
C = analyse(REC)

DIGNITY = [
    ("Sun", "Aries", 10, "exalted"), ("Sun", "Libra", 10, "debilitated"), ("Sun", "Leo", 5, "moolatrikona"), ("Sun", "Leo", 25, "own sign"),
    ("Moon", "Taurus", 2, "exalted"), ("Moon", "Taurus", 10, "moolatrikona"), ("Moon", "Scorpio", 3, "debilitated"), ("Moon", "Cancer", 9, "own sign"),
    ("Mars", "Capricorn", 28, "exalted"), ("Mars", "Cancer", 28, "debilitated"), ("Mars", "Aries", 5, "moolatrikona"), ("Mars", "Aries", 20, "own sign"), ("Mars", "Scorpio", 9, "own sign"),
    ("Mercury", "Virgo", 10, "exalted"), ("Mercury", "Virgo", 17, "moolatrikona"), ("Mercury", "Virgo", 25, "own sign"), ("Mercury", "Pisces", 15, "debilitated"),
    ("Jupiter", "Cancer", 5, "exalted"), ("Jupiter", "Capricorn", 5, "debilitated"), ("Jupiter", "Sagittarius", 5, "moolatrikona"), ("Jupiter", "Pisces", 5, "own sign"),
    ("Venus", "Pisces", 27, "exalted"), ("Venus", "Virgo", 27, "debilitated"), ("Venus", "Libra", 5, "moolatrikona"), ("Venus", "Taurus", 5, "own sign"),
    ("Saturn", "Libra", 20, "exalted"), ("Saturn", "Aries", 20, "debilitated"), ("Saturn", "Aquarius", 10, "moolatrikona"), ("Saturn", "Capricorn", 10, "own sign"),
    ("Mars", "Gemini", 10, "enemy's sign"), ("Sun", "Gemini", 10, "neutral sign"), ("Sun", "Sagittarius", 10, "friend's sign"),
    ("Venus", "Leo", 10, "enemy's sign"), ("Saturn", "Gemini", 10, "friend's sign"),
]


@pytest.mark.parametrize("planet,sign,deg,expected", DIGNITY)
def test_dignity_table(planet, sign, deg, expected):
    assert dignity_in_sign(planet, S[sign], deg)["status"] == expected


def test_nodes_get_no_dignity_and_varga_dignity_ignores_moolatrikona():
    assert dignity_in_sign("Rahu", 3, 10)["status"] == "not assigned"
    assert dignity_in_sign("Mercury", S["Virgo"])["status"] == "exalted"
    assert dignity_in_sign("Sun", S["Leo"])["status"] == "own sign"


def test_lordship_for_dhanu_lagna():
    assert C["lagna"]["sign"] == "Dhanu" and C["lagna"]["lord"] == "Jupiter"
    assert C["planets"]["Jupiter"]["owns_houses"] == [1, 4]
    assert C["planets"]["Mercury"]["owns_houses"] == [7, 10]
    assert C["planets"]["Sun"]["owns_houses"] == [9] and C["planets"]["Moon"]["owns_houses"] == [8]
    assert C["planets"]["Mars"]["owns_houses"] == [5, 12] and C["planets"]["Venus"]["owns_houses"] == [6, 11]
    assert C["planets"]["Saturn"]["owns_houses"] == [2, 3]
    assert sorted(h for p in C["planets"].values() for h in p.get("owns_houses", [])) == list(range(1, 13))
    assert "owns_houses" not in C["planets"]["Rahu"]


def test_houses_match_the_record():
    for n, g in REC.grahas.items():
        assert n in C["houses"][str(g.house)]["occupants"]
        assert C["planets"][n]["house"] == g.house and C["planets"][n]["sign"] == g.rashi
    assert sum(len(h["occupants"]) for h in C["houses"].values()) == 9
    assert [C["houses"][str(i)]["sign_number"] for i in range(1, 13)] == [(8 + i) % 12 + 1 for i in range(12)]


def test_aspects_are_whole_sign_graha_drishti():
    p = C["planets"]
    assert p["Saturn"]["house"] == 1 and p["Saturn"]["aspects_houses"] == [3, 7, 10]
    assert p["Jupiter"]["house"] == 7 and p["Jupiter"]["aspects_houses"] == [11, 1, 3]
    assert p["Mars"]["house"] == 12 and p["Mars"]["aspects_houses"] == [3, 6, 7]
    assert p["Sun"]["aspects_houses"] == [8]
    assert p["Moon"]["house"] == 9 and p["Moon"]["aspects_houses"] == [3]
    assert set(C["houses"]["3"]["aspected_by"]) == {"Saturn", "Jupiter", "Mars", "Moon"}
    assert "Jupiter" in p["Saturn"]["aspected_by"]


def test_combustion_uses_the_documented_orbs():
    p = C["planets"]
    assert p["Saturn"]["combust"]["is_combust"] and p["Saturn"]["combust"]["orb"] == 15
    assert p["Venus"]["retrograde"] and p["Venus"]["combust"]["orb"] == 8 and p["Venus"]["combust"]["is_combust"]
    # Mercury is retrograde here, 12.9 degrees from the Sun. Outside the 12 degree retrograde orb, inside the 14 degree direct orb.
    assert p["Mercury"]["retrograde"] and 12 < p["Mercury"]["combust"]["separation"] < 14
    assert not p["Mercury"]["combust"]["is_combust"]
    assert "combust" not in p["Sun"] and "combust" not in p["Rahu"]


def test_moon_phase_and_benefic_classification():
    assert C["moon"]["is_waxing"] is False and "Krishna" in C["moon"]["paksha"]
    assert 16 <= C["moon"]["tithi_number"] <= 30
    assert "Moon" in C["malefics"] and "Jupiter" in C["benefics"] and "Venus" in C["benefics"]
    assert "Mercury" in C["malefics"]          # joined by Saturn
    assert set(C["benefics"]) | set(C["malefics"]) == set(C["planets"]) and not set(C["benefics"]) & set(C["malefics"])


def test_exchange_and_dispositors():
    for ex in C["exchanges"]:
        a, b = ex["planets"]
        assert C["planets"][a]["dispositor"] == b and C["planets"][b]["dispositor"] == a
    assert C["planets"]["Moon"]["dispositor"] == "Sun"


def _chart(**over):
    """Minimal synthetic chart for rule tests. Every planet in a distinct neutral placement unless overridden."""
    base = {}
    for i, n in enumerate(("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")):
        base[n] = {"name": n, "house": 2 + i if 2 + i != 4 else 12, "sign_number": 2 + i, "sign": RASHIS[1 + i][0],
                   "dignity": {"status": "neutral sign", "strength": 0}, "dispositor": "X", "owns_houses": [], "aspects_houses": [],
                   "roles": [], "vargottama": False, "combust": {"is_combust": False}}
    for n in ("Rahu", "Ketu"):
        base[n] = {"name": n, "house": 11, "sign_number": 11, "sign": "Kumbha", "dignity": {"status": "not assigned", "strength": 0},
                   "dispositor": "X", "vargottama": False}
    for k, v in over.items():
        base[k].update(v)
    houses = {str(h): {"lord": "Sun", "occupants": [], "aspected_by": []} for h in range(1, 13)}
    return {"planets": base, "houses": houses, "exchanges": [], "lagna": {"lord": "Sun", "vargottama": False}}


def ids(chart):
    return {r["rule_id"] for r in evaluate(chart)}


def test_gajakesari_needs_jupiter_in_a_kendra_from_the_moon():
    assert "YOGA_GAJAKESARI" in ids(_chart(Moon={"house": 2}, Jupiter={"house": 5}))
    assert "YOGA_GAJAKESARI" in ids(_chart(Moon={"house": 2}, Jupiter={"house": 2}))
    assert "YOGA_GAJAKESARI" not in ids(_chart(Moon={"house": 2}, Jupiter={"house": 6}))


def test_mahapurusha_needs_both_dignity_and_kendra():
    strong = {"dignity": {"status": "exalted", "strength": 3}}
    assert "YOGA_HAMSA" in ids(_chart(Jupiter={"house": 10, **strong}))
    assert "YOGA_HAMSA" not in ids(_chart(Jupiter={"house": 9, **strong}))                       # dignity without kendra
    assert "YOGA_HAMSA" not in ids(_chart(Jupiter={"house": 10}))                                 # kendra without dignity
    assert "YOGA_SHASHA" in ids(_chart(Saturn={"house": 7, "dignity": {"status": "own sign", "strength": 2}}))


def test_budhaditya_and_chandra_mangala_need_the_same_sign():
    assert "YOGA_BUDHADITYA" in ids(_chart(Mercury={"sign_number": 2}))
    assert "YOGA_BUDHADITYA" not in ids(_chart())
    assert "YOGA_CHANDRA_MANGALA" in ids(_chart(Mars={"sign_number": 3}))


def test_raja_yoga_needs_a_kendra_lord_linked_to_a_trikona_lord():
    linked = _chart(Mars={"owns_houses": [10], "sign_number": 9}, Jupiter={"owns_houses": [9], "sign_number": 9})
    assert "YOGA_RAJA" in ids(linked)
    apart = _chart(Mars={"owns_houses": [10]}, Jupiter={"owns_houses": [9]})
    assert "YOGA_RAJA" not in ids(apart)
    wrong_houses = _chart(Mars={"owns_houses": [3], "sign_number": 9}, Jupiter={"owns_houses": [6], "sign_number": 9})
    assert "YOGA_RAJA" not in ids(wrong_houses)


def test_viparita_needs_a_dusthana_lord_in_a_dusthana():
    c = _chart(Sun={"house": 8})
    assert "YOGA_VIPARITA_RAJA" in ids(c)
    assert "YOGA_VIPARITA_RAJA" not in ids(_chart(Sun={"house": 5}))


def test_sample_chart_rules_and_rule_record_shape():
    fired = evaluate(C)
    assert {"YOGA_RAJA", "YOGA_VIPARITA_RAJA"} <= {r["rule_id"] for r in fired}
    assert "YOGA_GAJAKESARI" not in {r["rule_id"] for r in fired}      # Jupiter is 11th from the Moon here
    for r in fired:
        assert r["verification_status"] == "unverified" and r["chart_facts"] and r["condition"]
        assert "verse" in r["source_note"].lower()
    assert len({r.rule_id for r in RULES}) == len(RULES)
    for r in RULES:
        text = (r.condition_text + r.result_text).lower()
        for banned in ("chapter", "verse", "sloka", "bphs", "says in"):
            assert banned not in text, (r.rule_id, banned)
