"""The register of sources and rules. What is used, what has been verified, and what has not.

Nothing in this file claims more than has been checked. A rule has a source only when a named edition, translator,
chapter and verse have been read and recorded by a reviewer. At present no rule has one. Every interpretive rule the
engine applies is recorded here with its conditions and exceptions, so a reading can show exactly which principles it
used, and a reviewer can attach a verified passage to a rule without touching the reading code.

Astronomical references and classical texts validate different things. The first check positions and times.
The second would support interpretations. Neither is evidence for the other.
"""
from __future__ import annotations

import importlib.metadata as _md

REGISTER_VERSION = "1"
SCHOOL = "Parashari, as commonly taught. Sidereal zodiac, whole sign houses, Vimshottari Dasha"
UNVERIFIED = "Not yet verified against a classical text"
VERIFIED = "Verified against a named passage"

# ---- classical texts. None is used as a verified source yet ----
CLASSICAL = [
    {"work": "Brihat Parashara Hora Shastra", "status": "planned", "edition": None, "translator": None},
    {"work": "Brihat Jataka", "status": "planned", "edition": None, "translator": None},
    {"work": "Phaladeepika", "status": "planned", "edition": None, "translator": None},
    {"work": "Saravali", "status": "planned", "edition": None, "translator": None},
    {"work": "Jataka Parijata", "status": "planned", "edition": None, "translator": None},
    {"work": "Uttara Kalamrita", "status": "planned", "edition": None, "translator": None},
]
STATUS_WORDS = {"used": "Implemented and used", "reviewed": "Reviewed, not yet implemented", "planned": "Planned for future research. No edition selected, nothing verified"}

# ---- calculation and validation references. Each one is used, and by what ----
CALCULATION = [
    {"name": "Swiss Ephemeris", "role": "Planetary positions, Ascendant, ayanamsha", "status": "used", "how": "Called for every chart, through the pyswisseph binding, with its JPL based data files. The Moshier fallback is disabled"},
    {"name": "IANA Time Zone Database", "role": "Local clock time to Universal Time, with historical rules", "status": "used", "how": "Through Python zoneinfo and the tzdata package"},
    {"name": "GeoNames", "role": "Place names, coordinates and time zone names", "status": "used", "how": "Bundled city list. No online lookup"},
]
VALIDATION = [
    {"name": "NASA JPL Horizons, ephemeris DE441", "role": "Independent check of planetary longitudes", "status": "used",
     "how": "Apparent geocentric ecliptic longitudes of the Sun, Moon and five planets at three instants, retrieved December 10, 2026. Largest difference 0.09 arcsecond"},
    {"name": "Meeus, Astronomical Algorithms, through PyMeeus", "role": "Independent check of Julian Day, positions, ayanamsha and Ascendant", "status": "used", "how": "One full fixture chart, run on every test run"},
    {"name": "PyJHora library", "role": "Independent check of signs, Nakshatras, divisional charts and Dasha", "status": "used", "how": "Random charts on demand. It shares the Swiss Ephemeris for raw astronomy"},
    {"name": "Jagannatha Hora desktop program", "role": "Whole chart comparison", "status": "planned", "how": "The program has not been run against this engine"},
    {"name": "Parashara's Light", "role": "Whole chart comparison", "status": "planned", "how": "The program has not been run against this engine"},
]
CONTEXT = [   # history of the subject. Background only. Not evidence that any prediction is valid
    {"author": "David Pingree", "title": "Jyotiḥśāstra: Astral and Mathematical Literature", "detail": "A History of Indian Literature, volume VI, fascicle 4. Wiesbaden, Otto Harrassowitz, 1981"},
    {"author": "Audrius Beinorius", "title": "The Followers of the Stars: on the Early Sources and Historical Development of Indian Astrology", "detail": "Acta Orientalia Vilnensia 4, 2003, pages 119 to 149"},
]

# ---- interpretive principles used to weigh a life area ----
PRINCIPLES = {
    "P_LORD_FIRST": {"title": "The house lord comes first", "statement": "A house is judged first through its lord, by where the lord sits and by the lord's own condition.",
                     "conditions": "Always applied. The lord of each house of the area is located and assessed.", "exceptions": "None coded.", "klass": 2},
    "P_HOUSE_CLASS": {"title": "Supportive and demanding houses", "statement": "The 1st, 4th, 7th and 10th houses (kendras) and the 5th and 9th (trikonas) are supportive positions. The 6th, 8th and 12th (dusthanas) are demanding ones.",
                      "conditions": "Applied when the lord or a significator sits in one of the houses named.", "exceptions": "A dusthana is not read as demanding for the lord of a dusthana. Malefics in a dusthana serving a purpose is not coded.", "klass": 2},
    "P_DIGNITY": {"title": "Dignity and combustion", "statement": "A planet exalted, in Moolatrikona or in its own sign is strong. A debilitated planet, or one combust by nearness to the Sun, is weakened.",
                  "conditions": "Applied when the planet's dignity is other than neutral, or it is combust.", "exceptions": "Cancellation of debilitation (Neecha Bhanga) is not evaluated. Combustion orbs differ between authorities. No dignity is assigned to Rahu and Ketu.", "klass": 2},
    "P_INFLUENCE": {"title": "Benefic and malefic influence", "statement": "A natural benefic occupying or aspecting a house supports it. Saturn, Mars and other natural malefics add pressure, except in the 3rd, 6th, 10th and 11th houses, where they are read as productive.",
                    "conditions": "Applied when a planet occupies or aspects a house of the area.", "exceptions": "Functional benefic and malefic status is not weighed here. A significator sitting in its own area's house is not scored against it, because schools differ.", "klass": 2},
    "P_KARAKA": {"title": "The natural significator", "statement": "A natural significator is read beside the house lord. It does not replace it.",
                 "conditions": "Applied when the area has a significator that is not already one of its house lords.", "exceptions": "Only the first two significators enter the summary.", "klass": 2},
    "P_VARGA": {"title": "The divisional chart", "statement": "The relevant divisional chart can confirm or temper the reading. It does not overturn the birth chart.",
                "conditions": "Applied when the area has its own divisional chart and the house lord is one of the seven planets.", "exceptions": "Divisional positions depend on an accurate birth time.", "klass": 2},
    "P_WEIGHING": {"title": "How the label is reached", "statement": "The label sums up how the main factors stand together. When they disagree it is Mixed.",
                   "conditions": "Always applied.", "exceptions": "This order of weight is a convention of this application.", "klass": 3},
}
RULE_NOTES = {   # what is not evaluated, and where authorities are known to differ
    "YOGA_GAJAKESARI": "Strength of either planet is not required here. Some authorities ask that both be strong and unafflicted.",
    "YOGA_BUDHADITYA": "Distance between the two is not tested. Many discount the yoga when Mercury is combust, which is shown as a reducing factor.",
    "YOGA_CHANDRA_MANGALA": "Conjunction only. Some also accept mutual aspect.",
    "YOGA_RUCHAKA": "Kendra from the Lagna only. Some also count kendras from the Moon.",
    "YOGA_BHADRA": "Kendra from the Lagna only. Some also count kendras from the Moon.",
    "YOGA_HAMSA": "Kendra from the Lagna only. Some also count kendras from the Moon.",
    "YOGA_MALAVYA": "Kendra from the Lagna only. Some also count kendras from the Moon.",
    "YOGA_SHASHA": "Kendra from the Lagna only. Some also count kendras from the Moon.",
    "YOGA_RAJA": "Relative strength is not evaluated. Definitions vary widely between authorities.",
    "YOGA_DHANA": "A common simplification. Fuller statements add the Lagna lord and specific pairs.",
    "YOGA_VIPARITA_RAJA": "Freedom from other influence is not tested. Stricter readings require it.",
    "YOGA_PARIVARTANA": "The Maha, Dainya and Khala types are not distinguished.",
    "FACT_VARGOTTAMA": "A chart fact. No exception coded.",
    "LAGNA_LORD_STRONG": "A placement strength, not a named yoga.",
    "LAGNA_LORD_WEAK": "A placement strength, not a named yoga.",
}
KLASS = {1: VERIFIED, 2: "Commonly taught Parashari rule. " + UNVERIFIED, 3: "Interpretive convention of this application", 4: "Synthesis specific to this application"}


def _entry(rule_id: str, kind: str, statement: str, conditions: str, exceptions: str, areas, klass: int, title: str = "") -> dict:
    return {"id": rule_id, "title": title or statement.split(".")[0], "kind": kind, "statement": statement, "conditions": conditions, "exceptions": exceptions, "areas": list(areas),
            "school": SCHOOL, "source": None, "edition": None, "chapter_verse": None, "translator": None,
            "verified": False, "klass": klass, "status": KLASS[klass]}


def register() -> dict:
    """Every interpretive rule the engine can apply, keyed by id."""
    from .rules import RULES
    out = {pid: _entry(pid, "weighing principle", p["statement"], p["conditions"], p["exceptions"], ["all life areas"], p["klass"], p["title"]) for pid, p in PRINCIPLES.items()}
    for r in RULES:
        out[r.rule_id] = _entry(r.rule_id, "yoga or chart rule", f"{r.name}. {r.result_text}", r.condition_text, RULE_NOTES[r.rule_id], r.areas, 2)
    return out


def cite(rule_id: str) -> dict:
    """What a reading may show for one rule. A citation appears only when one has been verified."""
    e = register()[rule_id]
    ref = f"{e['source']}, {e['edition']}, {e['chapter_verse']}, translated by {e['translator']}" if e["verified"] else None
    return {"id": e["id"], "title": e["title"], "statement": e["statement"], "conditions": e["conditions"], "exceptions": e["exceptions"], "status": e["status"], "citation": ref}


def _places_version() -> str:
    """The version of the packaged city data, read from the note written when the compact place list was built."""
    import json
    from pathlib import Path
    try:
        return json.loads((Path(__file__).parent / "data_places.json").read_text(encoding="utf-8"))["geonamescache"]
    except (OSError, KeyError, ValueError):
        return "not recorded"


def runtime() -> dict:
    """The libraries and data actually loaded by this running engine."""
    def v(pkg):
        try:
            return _md.version(pkg)
        except Exception:
            return "not installed"
    import swisseph as swe
    return {"swiss_ephemeris_library": swe.version, "pyswisseph": v("pyswisseph"), "tzdata": v("tzdata"), "timezonefinder": v("timezonefinder"), "geonamescache": _places_version()}


def summary() -> dict:
    reg = register()
    return {"register_version": REGISTER_VERSION, "school": SCHOOL,
            "classical": [{**c, "status_words": STATUS_WORDS[c["status"]]} for c in CLASSICAL],
            "calculation": CALCULATION, "validation": [{**c, "status_words": STATUS_WORDS[c["status"]]} for c in VALIDATION], "context": CONTEXT,
            "rules": list(reg.values()), "rules_total": len(reg), "rules_verified": sum(1 for e in reg.values() if e["verified"]),
            "language_model": "No language model is used. Readings are produced by fixed rules applied to the calculated chart.", "runtime": runtime()}
