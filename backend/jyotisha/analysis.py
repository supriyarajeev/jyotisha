"""Chart facts derived from the calculation record. Deterministic, no interpretation.

Dignity, combustion, lordship, conjunction, aspect, dispositor, exchange,
Moon phase and Vargottama. Every table and threshold here is listed in
CALCULATION_CONVENTIONS.md section 10. Where schools differ the choice is
stated there and in the `conventions` block returned to the caller.
"""
from __future__ import annotations

from .vargas import varga_sign
from .zodiac import RASHIS

PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
NODES = ("Rahu", "Ketu")
GRAHAS = PLANETS + NODES

SIGN_LORD = [r[2] for r in RASHIS]
OWN_SIGNS = {p: [i for i, lord in enumerate(SIGN_LORD) if lord == p] for p in PLANETS}

# sign index, degree of deepest exaltation
EXALTATION = {"Sun": (0, 10), "Moon": (1, 3), "Mars": (9, 28), "Mercury": (5, 15),
              "Jupiter": (3, 5), "Venus": (11, 27), "Saturn": (6, 20)}
# sign index, from degree, to degree
MOOLATRIKONA = {"Sun": (4, 0, 20), "Moon": (1, 3, 30), "Mars": (0, 0, 12), "Mercury": (5, 15, 20),
                "Jupiter": (8, 0, 10), "Venus": (6, 0, 15), "Saturn": (10, 0, 20)}

FRIENDS = {
    "Sun": ("Moon", "Mars", "Jupiter"), "Moon": ("Sun", "Mercury"), "Mars": ("Sun", "Moon", "Jupiter"),
    "Mercury": ("Sun", "Venus"), "Jupiter": ("Sun", "Moon", "Mars"), "Venus": ("Mercury", "Saturn"),
    "Saturn": ("Mercury", "Venus"),
}
ENEMIES = {
    "Sun": ("Venus", "Saturn"), "Moon": (), "Mars": ("Mercury",), "Mercury": ("Moon",),
    "Jupiter": ("Mercury", "Venus"), "Venus": ("Sun", "Moon"), "Saturn": ("Sun", "Moon", "Mars"),
}

# Degrees from the Sun within which a planet counts as combust. (direct, retrograde)
COMBUSTION_ORB = {"Moon": (12, 12), "Mars": (17, 17), "Mercury": (14, 12),
                  "Jupiter": (11, 11), "Venus": (10, 8), "Saturn": (15, 15)}

# Houses aspected, counted from the planet's own house as 1.
ASPECTS = {"Sun": (7,), "Moon": (7,), "Mercury": (7,), "Venus": (7,),
           "Mars": (4, 7, 8), "Jupiter": (5, 7, 9), "Saturn": (3, 7, 10)}

NATURAL_MALEFICS = ("Sun", "Mars", "Saturn", "Rahu", "Ketu")
KENDRAS, TRIKONAS, DUSTHANAS, UPACHAYAS = (1, 4, 7, 10), (1, 5, 9), (6, 8, 12), (3, 6, 10, 11)

CONVENTIONS = {
    "dignity": "Whole sign. Exaltation, Moolatrikona range, own sign, then the natural relationship with the sign lord. Temporary and compound relationships are not applied.",
    "nodes": "No dignity, lordship or special aspect is assigned to Rahu and Ketu because schools differ.",
    "combustion": "Longitude distance from the Sun within the orb for that planet. Orbs in degrees. Moon 12, Mars 17, Mercury 14 (12 retrograde), Jupiter 11, Venus 10 (8 retrograde), Saturn 15.",
    "aspects": "Whole sign graha drishti. Every planet aspects the 7th. Mars also the 4th and 8th, Jupiter the 5th and 9th, Saturn the 3rd and 10th.",
    "benefics": "Natural benefics are Jupiter, Venus, a waxing Moon, and Mercury when not joined by a natural malefic. Natural malefics are Sun, Mars, Saturn, Rahu, Ketu, a waning Moon and an afflicted Mercury.",
    "vargottama": "A point is Vargottama when it holds the same sign in the Rashi and Navamsa charts.",
    "functional": "Helpful or challenging by lordship. The rising sign lord and lords of the 5th and 9th are favourable. A planet ruling an angular house (4, 7, 10) and a 5th or 9th is most favourable. Lords of the 6th, 8th and 12th are challenging, of the 3rd and 11th mildly so. Others are neutral.",
}


def _sep(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def dignity_in_sign(planet: str, sign: int, degree: float | None = None) -> dict:
    """Dignity of a planet in a sign. With no degree, Moolatrikona is not judged (used for Vargas)."""
    if planet in NODES:
        return {"status": "not assigned", "strength": 0, "detail": "No dignity is assigned to the nodes."}
    ex_sign, ex_deg = EXALTATION[planet]
    mt_sign, mt_from, mt_to = MOOLATRIKONA[planet]
    if degree is not None and sign == mt_sign and mt_from <= degree < mt_to:
        # Moon in Taurus and Mercury in Virgo are exalted in the early degrees and Moolatrikona after.
        return {"status": "moolatrikona", "strength": 2,
                "detail": f"In its Moolatrikona range ({mt_from} to {mt_to} degrees of {RASHIS[sign][0]})."}
    if sign == ex_sign and not (degree is not None and planet == "Mercury" and degree >= 20):
        return {"status": "exalted", "strength": 3,
                "detail": f"In its sign of exaltation, {RASHIS[sign][0]}. Deepest exaltation is at {ex_deg} degrees."}
    if sign == (ex_sign + 6) % 12:
        return {"status": "debilitated", "strength": -3,
                "detail": f"In its sign of debilitation, {RASHIS[sign][0]}."}
    if sign in OWN_SIGNS[planet]:
        return {"status": "own sign", "strength": 2, "detail": f"In its own sign, {RASHIS[sign][0]}."}
    lord = SIGN_LORD[sign]
    if lord in FRIENDS[planet]:
        return {"status": "friend's sign", "strength": 1, "detail": f"In {RASHIS[sign][0]}, ruled by its natural friend {lord}."}
    if lord in ENEMIES[planet]:
        return {"status": "enemy's sign", "strength": -1, "detail": f"In {RASHIS[sign][0]}, ruled by its natural enemy {lord}."}
    return {"status": "neutral sign", "strength": 0, "detail": f"In {RASHIS[sign][0]}, ruled by {lord}, a natural neutral."}


def functional_nature(owned: list[int]) -> dict:
    """Helpful or challenging for this Lagna, from the houses a planet rules. A simplified, commonly taught scheme."""
    good = [h for h in owned if h in (1, 5, 9)]
    bad = [h for h in owned if h in (6, 8, 12)]
    mild = [h for h in owned if h in (3, 11)]
    if any(h in (4, 7, 10) for h in owned) and any(h in (5, 9) for h in owned):
        return {"label": "most favourable", "reason": "It rules both an angular house and a house of fortune."}
    if 1 in owned:
        return {"label": "favourable", "reason": "It rules the rising sign."}
    if good and not bad:
        return {"label": "favourable", "reason": "It rules a house of fortune."}
    if good and bad:
        return {"label": "mixed", "reason": "It rules one house of fortune and one house of difficulty."}
    if bad:
        return {"label": "challenging", "reason": "It rules a house of difficulty."}
    if mild:
        return {"label": "mildly challenging", "reason": "It rules a house of effort and desire."}
    return {"label": "neutral", "reason": "It rules angular or neutral houses only."}


def analyse(record) -> dict:
    lagna_sign = record.lagna.rashi_number - 1
    g = record.grahas
    sign_of = {n: g[n].rashi_number - 1 for n in GRAHAS}
    house_of = {n: g[n].house for n in GRAHAS}

    def house_sign(h: int) -> int:
        return (lagna_sign + h - 1) % 12

    def lord_of(h: int) -> str:
        return SIGN_LORD[house_sign(h)]

    owned = {p: [h for h in range(1, 13) if lord_of(h) == p] for p in PLANETS}

    elong = (g["Moon"].longitude - g["Sun"].longitude) % 360.0
    waxing = elong < 180.0
    tithi = int(elong // 12) + 1
    moon = {"elongation": elong, "paksha": "Shukla (waxing)" if waxing else "Krishna (waning)",
            "tithi_number": tithi, "is_waxing": waxing}

    conj = {n: [m for m in GRAHAS if m != n and sign_of[m] == sign_of[n]] for n in GRAHAS}
    mercury_afflicted = any(m in NATURAL_MALEFICS for m in conj["Mercury"])
    benefics = ["Jupiter", "Venus"] + (["Moon"] if waxing else []) + ([] if mercury_afflicted else ["Mercury"])
    malefics = [n for n in GRAHAS if n not in benefics]

    aspects_to_house = {h: [] for h in range(1, 13)}
    aspects_from = {}
    for p in PLANETS:
        targets = [((house_of[p] + k - 2) % 12) + 1 for k in ASPECTS[p]]
        aspects_from[p] = targets
        for h in targets:
            aspects_to_house[h].append(p)

    planets = {}
    for n in GRAHAS:
        pt = g[n]
        d1 = dignity_in_sign(n, sign_of[n], pt.degrees_in_rashi)
        d9_sign = varga_sign(pt.longitude, 9)
        entry = {
            "name": n,
            "sign": pt.rashi, "sign_number": pt.rashi_number, "house": pt.house,
            "degrees_in_sign": pt.degrees_in_rashi, "degrees_dms": pt.degrees_in_rashi_dms,
            "nakshatra": pt.nakshatra, "pada": pt.pada, "nakshatra_lord": pt.nakshatra_lord,
            "retrograde": bool(pt.retrograde) if n in PLANETS and n not in ("Sun", "Moon") else None,
            "dignity": d1,
            "navamsa_sign": RASHIS[d9_sign][0],
            "navamsa_dignity": dignity_in_sign(n, d9_sign),
            "vargottama": d9_sign == sign_of[n],
            "dispositor": SIGN_LORD[sign_of[n]],
            "conjunct": conj[n],
            "aspected_by": [p for p in aspects_to_house[house_of[n]] if p != n],
            "nature": "benefic" if n in benefics else "malefic",
        }
        if n in PLANETS:
            entry["owns_houses"] = owned[n]
            entry["aspects_houses"] = aspects_from[n]
            roles = []
            if any(h in TRIKONAS for h in owned[n]):
                roles.append("trikona lord")
            if any(h in KENDRAS for h in owned[n]):
                roles.append("kendra lord")
            if any(h in DUSTHANAS for h in owned[n]):
                roles.append("dusthana lord")
            if any(h in (4, 7, 10) for h in owned[n]) and any(h in (5, 9) for h in owned[n]):
                roles.append("yogakaraka")
            entry["roles"] = roles
            entry["functional"] = functional_nature(owned[n])
        if n in COMBUSTION_ORB:
            direct, retro = COMBUSTION_ORB[n]
            orb = retro if entry["retrograde"] else direct
            sep = _sep(pt.longitude, g["Sun"].longitude)
            entry["combust"] = {"is_combust": sep <= orb, "separation": sep, "orb": orb}
        if n in NODES:
            entry["functional"] = {"label": "varies", "reason": "Rahu and Ketu rule no house. They act through the planets they are with and the lord of their sign."}
        planets[n] = entry

    houses = {}
    for h in range(1, 13):
        s = house_sign(h)
        houses[str(h)] = {
            "house": h, "sign": RASHIS[s][0], "sign_number": s + 1, "lord": SIGN_LORD[s],
            "lord_house": house_of[SIGN_LORD[s]],
            "occupants": [n for n in GRAHAS if house_of[n] == h],
            "aspected_by": aspects_to_house[h],
        }

    exchanges = []
    for i, a in enumerate(PLANETS):
        for b in PLANETS[i + 1:]:
            if SIGN_LORD[sign_of[a]] == b and SIGN_LORD[sign_of[b]] == a:
                exchanges.append({"planets": [a, b], "houses": [house_of[a], house_of[b]]})

    lagna_d9 = varga_sign(record.lagna.longitude, 9)
    return {
        "lagna": {"sign": record.lagna.rashi, "sign_number": record.lagna.rashi_number, "lord": SIGN_LORD[lagna_sign],
                  "navamsa_sign": RASHIS[lagna_d9][0], "vargottama": lagna_d9 == lagna_sign},
        "moon": moon,
        "benefics": benefics,
        "malefics": malefics,
        "planets": planets,
        "houses": houses,
        "exchanges": exchanges,
        "conventions": CONVENTIONS,
    }
