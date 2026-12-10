"""Traditional rule library. Machine checkable conditions over chart facts.

Status of every rule here is `unverified`. The conditions are the commonly
taught ones, but no chapter and verse has been checked against an identified
edition by a reviewer. So no rule is ever presented with a classical citation.
See ASTROLOGY_RULES.md. A rule fires only when every required condition holds.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from .analysis import DUSTHANAS, KENDRAS, PLANETS, TRIKONAS

SOURCE_NOTE = "Commonly taught Parashari principle. Verse level source record not yet verified."


@dataclass(frozen=True)
class Rule:
    rule_id: str
    name: str
    kind: str
    areas: tuple[str, ...]            # life areas the rule bears on. "general" applies everywhere
    polarity: str                     # supporting, opposing, neutral
    condition_text: str
    result_text: str
    check: Callable[[dict], Optional[dict]]
    tradition: str = "general_parashari"
    verification_status: str = "unverified"


def _kendra_from(a_house: int, b_house: int) -> bool:
    return (a_house - b_house) % 12 in (0, 3, 6, 9)


def _mutual_aspect(a: dict, b: dict) -> bool:
    return b["house"] in a.get("aspects_houses", ()) and a["house"] in b.get("aspects_houses", ())


def _associated(a: dict, b: dict) -> Optional[str]:
    if a["sign_number"] == b["sign_number"]:
        return "conjunction"
    if a["dispositor"] == b["name"] and b["dispositor"] == a["name"]:
        return "exchange of signs"
    if _mutual_aspect(a, b):
        return "mutual aspect"
    return None


def _weakness(c: dict, names) -> str:
    """Conditions that tradition reads as reducing a yoga. They never cancel it here. They are stated beside it."""
    p, lagna_lord, notes = c["planets"], c["lagna"]["lord"], []
    for n in names:
        e, why = p[n], []
        if e["dignity"]["status"] == "debilitated":
            why.append("debilitated")
        if e.get("combust", {}).get("is_combust"):
            why.append("combust")
        if e["house"] in DUSTHANAS:
            why.append(f"placed in house {e['house']}, a house of difficulty")
        bad = [h for h in e.get("owns_houses", ()) if h in DUSTHANAS]
        if bad and n != lagna_lord:
            why.append(f"also lord of house {', '.join(map(str, bad))}")
        if why:
            notes.append(f"{n} is {', '.join(why)}")
    return (" Weakening factors. " + ". ".join(notes) + ". Tradition reads these as reducing the result.") if notes else ""


def _gajakesari(c):
    p = c["planets"]
    if _kendra_from(p["Jupiter"]["house"], p["Moon"]["house"]):
        return {"facts": f"Jupiter is in house {p['Jupiter']['house']} and the Moon in house {p['Moon']['house']}, a kendra apart."
                         + _weakness(c, ("Jupiter", "Moon"))}


def _budhaditya(c):
    p = c["planets"]
    if p["Sun"]["sign_number"] == p["Mercury"]["sign_number"]:
        note = " Mercury is combust here, which tradition treats as weakening." if p["Mercury"]["combust"]["is_combust"] else ""
        return {"facts": f"Sun and Mercury are together in {p['Sun']['sign']}, house {p['Sun']['house']}.{note}"}


def _chandra_mangala(c):
    p = c["planets"]
    if p["Moon"]["sign_number"] == p["Mars"]["sign_number"]:
        return {"facts": f"Moon and Mars are together in {p['Moon']['sign']}, house {p['Moon']['house']}."}


def _mahapurusha(planet: str):
    def check(c):
        e = c["planets"][planet]
        if e["house"] in KENDRAS and e["dignity"]["status"] in ("own sign", "exalted", "moolatrikona"):
            note = f" {planet} is combust here, which tradition treats as weakening." if e.get("combust", {}).get("is_combust") else ""
            return {"facts": f"{planet} is {e['dignity']['status']} in {e['sign']}, in house {e['house']}, a kendra from the Lagna.{note}"}
    return check


def _raja(c):
    p = c["planets"]
    found, involved = [], []
    names = list(PLANETS)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ka = any(h in KENDRAS for h in p[a]["owns_houses"])
            ta = any(h in TRIKONAS for h in p[a]["owns_houses"])
            kb = any(h in KENDRAS for h in p[b]["owns_houses"])
            tb = any(h in TRIKONAS for h in p[b]["owns_houses"])
            if not ((ka and tb) or (kb and ta)):
                continue
            how = _associated(p[a], p[b])
            if how:
                involved += [a, b]
                found.append(f"{a} (lord of {', '.join(map(str, p[a]['owns_houses']))}) and {b} "
                             f"(lord of {', '.join(map(str, p[b]['owns_houses']))}) are linked by {how}")
    for n in PLANETS:
        if "yogakaraka" in p[n]["roles"]:
            found.append(f"{n} alone rules a kendra and a trikona (houses {', '.join(map(str, p[n]['owns_houses']))}), "
                         f"which makes it the yogakaraka for this Lagna")
            involved.append(n)
    if found:
        return {"facts": ". ".join(found) + "." + _weakness(c, sorted(set(involved), key=PLANETS.index))}


def _dhana(c):
    p = c["planets"]
    wealth = (2, 5, 9, 11)
    lords = {}
    for n in PLANETS:
        hs = [h for h in p[n]["owns_houses"] if h in wealth]
        if hs:
            lords[n] = hs
    found, involved = [], []
    names = sorted(lords)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if set(lords[a]) == set(lords[b]):
                continue
            how = _associated(p[a], p[b])
            if how:
                involved += [a, b]
                found.append(f"{a} (lord of {', '.join(map(str, lords[a]))}) and {b} (lord of {', '.join(map(str, lords[b]))}) are linked by {how}")
    if found:
        return {"facts": ". ".join(found) + "." + _weakness(c, sorted(set(involved), key=PLANETS.index))}


def _viparita(c):
    p, h = c["planets"], c["houses"]
    found = []
    for house, label in ((6, "Harsha"), (8, "Sarala"), (12, "Vimala")):
        lord = h[str(house)]["lord"]
        placed = p[lord]["house"]
        if placed in DUSTHANAS:
            same = " This planet is also the Lagna lord, and tradition reads a Lagna lord in a house of difficulty as a strain, so the two readings pull against each other." if lord == c["lagna"]["lord"] else ""
            found.append(f"The lord of house {house}, {lord}, sits in house {placed} ({label}).{same}".rstrip("."))
    if found:
        return {"facts": ". ".join(found) + "."}


def _parivartana(c):
    if c["exchanges"]:
        parts = []
        for ex in c["exchanges"]:
            a, b = ex["planets"]
            ha, hb = ex["houses"]
            kind = "Dainya" if (ha in DUSTHANAS or hb in DUSTHANAS) else "Khala" if 3 in (ha, hb) else "Maha"
            parts.append(f"{a} in house {ha} and {b} in house {hb} occupy each other's signs ({kind} Parivartana)")
        return {"facts": ". ".join(parts) + "."}


def _vargottama(c):
    names = [n for n, e in c["planets"].items() if e["vargottama"]]
    if c["lagna"]["vargottama"]:
        names.insert(0, "Lagna")
    if names:
        return {"facts": f"{', '.join(names)} hold the same sign in the Rashi and Navamsa charts."}


def _lagna_lord_strong(c):
    e = c["planets"][c["lagna"]["lord"]]
    if e["house"] in KENDRAS + TRIKONAS and e["dignity"]["strength"] >= 0:
        return {"facts": f"The Lagna lord {e['name']} is in house {e['house']} with dignity {e['dignity']['status']}."}


def _lagna_lord_weak(c):
    e = c["planets"][c["lagna"]["lord"]]
    if e["house"] in DUSTHANAS or e["dignity"]["status"] == "debilitated":
        return {"facts": f"The Lagna lord {e['name']} is in house {e['house']} with dignity {e['dignity']['status']}."}


RULES: tuple[Rule, ...] = (
    Rule("YOGA_GAJAKESARI", "Gajakesari Yoga", "yoga", ("general", "fortune", "education", "career"), "supporting",
         "Jupiter in a kendra (1st, 4th, 7th or 10th) counted from the Moon.",
         "Traditionally associated with good judgment, reputation and lasting esteem.", _gajakesari),
    Rule("YOGA_BUDHADITYA", "Budhaditya Yoga", "yoga", ("education", "career", "general"), "supporting",
         "Sun and Mercury in the same sign.",
         "Traditionally associated with intelligence, skill in communication and analytical ability.", _budhaditya),
    Rule("YOGA_CHANDRA_MANGALA", "Chandra Mangala Yoga", "yoga", ("wealth",), "supporting",
         "Moon and Mars in the same sign.",
         "Traditionally associated with earning capacity and enterprise.", _chandra_mangala),
    Rule("YOGA_RUCHAKA", "Ruchaka Yoga", "yoga", ("general", "career", "courage"), "supporting",
         "Mars in its own or exaltation sign, in a kendra from the Lagna.",
         "One of the five Mahapurusha yogas. Traditionally associated with courage, drive and command.", _mahapurusha("Mars")),
    Rule("YOGA_BHADRA", "Bhadra Yoga", "yoga", ("general", "education", "career"), "supporting",
         "Mercury in its own or exaltation sign, in a kendra from the Lagna.",
         "One of the five Mahapurusha yogas. Traditionally associated with intellect, learning and eloquence.", _mahapurusha("Mercury")),
    Rule("YOGA_HAMSA", "Hamsa Yoga", "yoga", ("general", "spirituality", "fortune"), "supporting",
         "Jupiter in its own or exaltation sign, in a kendra from the Lagna.",
         "One of the five Mahapurusha yogas. Traditionally associated with wisdom, righteousness and respect.", _mahapurusha("Jupiter")),
    Rule("YOGA_MALAVYA", "Malavya Yoga", "yoga", ("general", "marriage", "home"), "supporting",
         "Venus in its own or exaltation sign, in a kendra from the Lagna.",
         "One of the five Mahapurusha yogas. Traditionally associated with comfort, refinement and harmonious relationships.", _mahapurusha("Venus")),
    Rule("YOGA_SHASHA", "Shasha Yoga", "yoga", ("general", "career"), "supporting",
         "Saturn in its own or exaltation sign, in a kendra from the Lagna.",
         "One of the five Mahapurusha yogas. Traditionally associated with authority, discipline and endurance.", _mahapurusha("Saturn")),
    Rule("YOGA_RAJA", "Raja Yoga", "yoga", ("career", "fortune", "general"), "supporting",
         "The lord of a kendra and the lord of a trikona joined by conjunction, mutual aspect or exchange, or one planet ruling both.",
         "Traditionally associated with rise in status, authority and recognition, mainly during the periods of the planets involved.", _raja),
    Rule("YOGA_DHANA", "Dhana Yoga", "yoga", ("wealth",), "supporting",
         "Any two of the lords of the 2nd, 5th, 9th and 11th houses, ruling different houses of that set, joined by conjunction, mutual aspect or exchange. Not all four need be linked.",
         "Traditionally associated with the accumulation of wealth, mainly during the periods of the planets involved.", _dhana),
    Rule("YOGA_VIPARITA_RAJA", "Viparita Raja Yoga", "yoga", ("obstacles", "general"), "supporting",
         "At least one of three forms. Harsha, the 6th lord in the 6th, 8th or 12th. Sarala, the 8th lord there. Vimala, the 12th lord there. One form is enough under the rule selected here.",
         "Traditionally read as gain that comes after or through difficulty.", _viparita),
    Rule("YOGA_PARIVARTANA", "Parivartana Yoga", "yoga", ("general",), "neutral",
         "Two planets each placed in a sign ruled by the other.",
         "Links the affairs of the two houses involved. Maha Parivartana is read as favourable, Dainya as mixed with difficulty, Khala as variable.", _parivartana),
    Rule("FACT_VARGOTTAMA", "Vargottama", "strength", ("general",), "supporting",
         "A point in the same sign in the Rashi and Navamsa charts.",
         "Traditionally treated as a mark of added strength and steadiness for that point.", _vargottama),
    Rule("LAGNA_LORD_STRONG", "Well placed Lagna lord", "placement", ("health", "general"), "supporting",
         "The Lagna lord in a kendra or trikona and not in a sign of debilitation or enmity.",
         "Traditionally associated with vitality, self direction and resilience.", _lagna_lord_strong),
    Rule("LAGNA_LORD_WEAK", "Strained Lagna lord", "placement", ("health", "general"), "opposing",
         "The Lagna lord in the 6th, 8th or 12th house, or debilitated.",
         "Traditionally read as a need for more effort to maintain vitality and direction.", _lagna_lord_weak),
)


def evaluate(chart: dict) -> list[dict]:
    """All rules whose conditions are fully met for this chart."""
    fired = []
    for r in RULES:
        hit = r.check(chart)
        if hit:
            fired.append({
                "rule_id": r.rule_id, "name": r.name, "kind": r.kind, "areas": list(r.areas), "polarity": r.polarity,
                "condition": r.condition_text, "traditional_result": r.result_text, "chart_facts": hit["facts"],
                "tradition": r.tradition, "verification_status": r.verification_status, "source_note": SOURCE_NOTE,
            })
    return fired
