"""Planet profiles, Dasha period explanations and birth time sensitivity.

Everything here is read from the calculated chart. Nothing is computed in the browser and no
language model is involved. Each sentence states a fact of the chart, or a commonly taught
Parashari reading of that fact, and says which it is.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from typing import Optional

from . import reading as R
from .analysis import DUSTHANAS, ENEMIES, FRIENDS, KENDRAS, PLANETS, TRIKONAS
from .birth import BirthInput, calculate_birth_identity
from .config import CalculationConfig
from .consult import AREAS, HOUSE_MEANS, SIGNIFIES, _a, _condition, _join, _ordinal
from .dasha import running
from .ephemeris import EphemerisEngine
from .vargas import TIME_SENSITIVE, VARGAS, varga_sign
from .zodiac import RASHIS

GRAHA_NAMES = {  # English name -> Sanskrit name, with the common alternative
    "Sun": ("Sūrya", "Ravi"), "Moon": ("Chandra", "Soma"), "Mars": ("Maṅgala", "Kuja"), "Mercury": ("Budha", ""),
    "Jupiter": ("Guru", "Bṛhaspati"), "Venus": ("Śukra", ""), "Saturn": ("Śani", ""), "Rahu": ("Rāhu", ""), "Ketu": ("Ketu", ""),
}
ENGLISH_SIGN = {r[0]: r[1] for r in RASHIS}
ORDER = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]


def _day(iso: str) -> str:
    return R.day(iso)


def _sign(name: str) -> str:
    return f"{name} ({ENGLISH_SIGN[name]})"


def _areas_for(c: dict, planet: str) -> list[dict]:
    """Life areas this planet bears on, with the reason. Lordship, occupation or natural signification."""
    e, out = c["planets"][planet], []
    for key, a in AREAS.items():
        why = []
        for h in a["houses"]:
            if c["houses"][str(h)]["lord"] == planet:
                why.append(f"lord of the {_ordinal(h)} house")
            if e["house"] == h:
                why.append(f"placed in the {_ordinal(h)} house")
        if planet in a["karakas"]:
            why.append("natural significator")
        if why:
            out.append({"key": key, "label": a["label"], "why": ", ".join(why)})
    return out


def _periods(bundle: dict, planet: str, now: datetime) -> dict:
    d, run = bundle["dasha"], running(bundle["dasha"], now)
    md = next((m for m in d["mahadashas"] if m["lord"] == planet and m["end"] > d["birth"]), None)
    nxt = None
    for m in d["mahadashas"]:
        for a in m["antardashas"]:
            if a["lord"] == planet and datetime.fromisoformat(a["end"]) > now and nxt is None:
                nxt = {"mahadasha": m["lord"], "start": a["start"], "end": a["end"],
                       "is_current": datetime.fromisoformat(a["start"]) <= now}
    levels = [lvl for lvl in ("mahadasha", "antardasha", "pratyantardasha") if run and run[lvl]["lord"] == planet]
    return {"mahadasha": ({"start": md["start"], "end": md["end"]} if md else None), "next_antardasha": nxt, "running_as": levels}


def planet_profile(bundle: dict, name: str, now: Optional[datetime] = None) -> dict:
    """Everything the chart says about one graha, for the detail panel."""
    now = now or datetime.now(timezone.utc)
    c, rec = bundle["analysis"], bundle["record"]
    e, g = c["planets"][name], rec["grahas"][name]
    sk, alt = GRAHA_NAMES[name]
    is_planet = name in PLANETS

    facts = [["Sanskrit name", sk + (f", also {alt}" if alt else "")],
             ["Longitude", f"{g['longitude']:.4f}° sidereal"],
             ["Rāśi", f"{_sign(e['sign'])}, {e['degrees_dms']}"],
             ["House", f"{_ordinal(e['house'])} from the Lagna. {HOUSE_MEANS[e['house']][0].upper() + HOUSE_MEANS[e['house']][1:]}"],
             ["Nakshatra", f"{e['nakshatra']}, Pada {e['pada']}. Lord {e['nakshatra_lord']}"],
             ["Motion", "Always retrograde, as a mean node" if not is_planet and rec["config"]["node_type"] == "mean"
              else "Retrograde or direct by the true node's motion" if not is_planet
              else "Retrograde" if e["retrograde"] else "Direct"],
             ["Dignity", e["dignity"]["status"].capitalize() + ". " + e["dignity"]["detail"]],
             ["Sign lord (dispositor)", e["dispositor"]]]
    if is_planet:
        owned = e["owns_houses"]
        facts.append(["Rules", f"The {_join([_ordinal(h) for h in owned])} house{'s' if len(owned) > 1 else ''}. " + "; ".join(HOUSE_MEANS[h][0].upper() + HOUSE_MEANS[h][1:] for h in owned)])
        facts.append(["Aspects", f"The {_join([_ordinal(h) for h in e['aspects_houses']])} house{'s' if len(e['aspects_houses']) > 1 else ''}"])
        if name != "Sun":
            cb = e["combust"]
            facts.append(["Combustion", f"{'Combust' if cb['is_combust'] else 'Not combust'}. {cb['separation']:.1f}° from the Sun, limit {cb['orb']}°"])
    facts.append(["Conjunct", _join(e["conjunct"]) if e["conjunct"] else "No planet shares its sign"])
    facts.append(["Aspected by", _join(e["aspected_by"]) if e["aspected_by"] else "No planet"])
    facts.append(["Natural nature", e["nature"].capitalize()])
    facts.append(["For this Lagna", e["functional"]["label"].capitalize() + ". " + e["functional"]["reason"]])

    vargas = []
    for n in sorted(VARGAS):
        s = bundle["vargas"][str(n)]["placements"][name]
        vargas.append([f"D{n}", "Rāśi, the birth chart" if n == 1 else VARGAS[n][0], RASHIS[s - 1][0], "Yes" if n in TIME_SENSITIVE else "No"])

    role = []
    role.append(f"{name} naturally signifies {SIGNIFIES[name]}.")
    if is_planet:
        owned = e["owns_houses"]
        role.append(f"For {c['lagna']['sign']} Lagna it rules the {_join([_ordinal(h) for h in owned])} house{'s' if len(owned) > 1 else ''} "
                    f"and sits in the {_ordinal(e['house'])}, so the affairs of {_join([R.HOUSE_PLAIN[h] for h in owned])} are carried into {R.HOUSE_PLAIN[e['house']]}.")
        st = e["dignity"]["strength"]
        role.append("It is in a sign of strength, so tradition expects it to deliver what it rules with ease." if st >= 2
                    else "It is in its sign of debilitation, so tradition expects what it rules to need more effort." if st == -3
                    else f"It is in {_a(e['dignity']['status'])}, which tradition reads as a middling ability to deliver.")
        if e["house"] in DUSTHANAS:
            role.append(f"The {_ordinal(e['house'])} is a house of difficulty, which tradition reads as results that come after obstacles.")
        elif e["house"] in KENDRAS or e["house"] in TRIKONAS:
            role.append(f"The {_ordinal(e['house'])} is one of the strong houses, which helps it act.")
    else:
        role.append(f"{name} rules no sign. It is read through its sign lord {e['dispositor']}, which sits in the {_ordinal(c['planets'][e['dispositor']]['house'])} house, "
                    f"and through any planet that shares its sign.")
    if e["conjunct"]:
        role.append(f"It shares {e['sign']} with {_join(e['conjunct'])}. Planets in one sign are read together.")
    if e["vargottama"]:
        role.append("It holds the same sign in the Rāśi chart and the Navamsa. This is called Vargottama and is read as added strength.")
    elif is_planet:
        role.append(f"In the Navamsa it moves to {e['navamsa_sign']}, {_a(e['navamsa_dignity']['status'])}.")
    yogas = [r for r in bundle["rules"] if r["kind"] == "yoga" and name in r["chart_facts"]]
    for r in yogas:
        role.append(f"It takes part in {r['name']}. {r['chart_facts']}")

    per = _periods(bundle, name, now)
    timing = []
    if per["running_as"]:
        timing.append(f"{name} rules the running {_join(per['running_as'])}, so tradition reads its houses and significations as active now.")
    if per["mahadasha"]:
        m = per["mahadasha"]
        when = "ran" if datetime.fromisoformat(m["end"]) <= now else "runs"
        timing.append(f"{name} Mahadasha {when} from {_day(m['start'])} to {_day(m['end'])}, age {R.age_at(bundle, m['start']):g} to {R.age_at(bundle, m['end']):g}.")
    if per["next_antardasha"]:
        a = per["next_antardasha"]
        timing.append(f"The {'current' if a['is_current'] else 'next'} {name} Antardasha runs from {_day(a['start'])} to {_day(a['end'])}, inside {a['mahadasha']} Mahadasha.")
    if not timing:
        timing.append(f"No {name} period falls within the remaining part of the 120 year cycle.")

    return {
        "name": name, "sanskrit": sk, "alternative": alt, "glyph": name[:2],
        "headline": f"{name} in {e['sign']}, {_ordinal(e['house'])} house",
        "summary": f"{e['degrees_dms']} {_sign(e['sign'])}. {e['nakshatra']} Pada {e['pada']}. {e['dignity']['status'].capitalize()}"
                   + (f". {_condition(e)}" if _condition(e) != "None" else "") + ".",
        "facts": facts, "vargas": {"columns": ["Chart", "Name", "Sign", "Time sensitive"], "rows": vargas},
        "role": role, "timing": timing, "areas": _areas_for(c, name),
        "yogas": [r["name"] for r in yogas],
    }


def lagna_profile(bundle: dict) -> dict:
    c, rec = bundle["analysis"], bundle["record"]
    lg, lord = rec["lagna"], c["lagna"]["lord"]
    le = c["planets"][lord]
    h1 = c["houses"]["1"]
    facts = [["Sanskrit name", "Lagna, also Udaya Lagna"],
             ["Longitude", f"{lg['longitude']:.4f}° sidereal"],
             ["Rāśi", f"{_sign(lg['rashi'])}, {lg['degrees_in_rashi_dms']}"],
             ["Nakshatra", f"{lg['nakshatra']}, Pada {lg['pada']}. Lord {lg['nakshatra_lord']}"],
             ["Lagna lord", f"{lord}, in the {_ordinal(le['house'])} house in {le['sign']}, {le['dignity']['status']}"],
             ["Planets in the Lagna", _join(h1["occupants"]) if h1["occupants"] else "None"],
             ["Aspected by", _join(h1["aspected_by"]) if h1["aspected_by"] else "No planet"],
             ["Navamsa Lagna", c["lagna"]["navamsa_sign"] + (". Vargottama" if c["lagna"]["vargottama"] else "")]]
    vargas = [[f"D{n}", "Rāśi, the birth chart" if n == 1 else VARGAS[n][0], RASHIS[bundle["vargas"][str(n)]["placements"]["Lagna"] - 1][0], "Yes" if n in TIME_SENSITIVE else "No"]
              for n in sorted(VARGAS)]
    role = ["The Lagna is the sign rising on the eastern horizon at birth. Every house is counted from it, so it fixes which planet rules which part of life.",
            f"It changes sign about every two hours and moves about one degree every four minutes, so it depends on an accurate birth time more than anything else in the chart.",
            f"The Lagna lord {lord} sits in the {_ordinal(le['house'])} house, the area of {R.HOUSE_PLAIN[le['house']]}."]
    return {"name": "Lagna", "sanskrit": "Lagna", "alternative": "Udaya Lagna", "glyph": "La",
            "headline": f"Lagna in {lg['rashi']}", "summary": f"{lg['degrees_in_rashi_dms']} {_sign(lg['rashi'])}. {lg['nakshatra']} Pada {lg['pada']}.",
            "facts": facts, "vargas": {"columns": ["Chart", "Name", "Sign", "Time sensitive"], "rows": vargas},
            "role": role, "timing": [], "areas": [], "yogas": []}


def profiles(bundle: dict, now: Optional[datetime] = None) -> dict:
    out = {"Lagna": lagna_profile(bundle)}
    for n in ORDER:
        out[n] = planet_profile(bundle, n, now)
    return out


def _relation(a: str, b: str) -> str:
    if a == b:
        return "the same planet"
    if a not in PLANETS or b not in PLANETS:
        return "not rated, because the nodes have no fixed friendships in this framework"
    def one(x, y):
        return "friend" if y in FRIENDS[x] else "enemy" if y in ENEMIES[x] else "neutral"
    ab, ba = one(a, b), one(b, a)
    if ab == ba:
        return {"friend": "natural friends", "enemy": "natural enemies", "neutral": "neutral to each other"}[ab]
    return f"mixed. {a} treats {b} as {_art(ab)} and {b} treats {a} as {_art(ba)}"


def _art(word: str) -> str:
    return ("an " if word[0] in "aeiou" else "a ") + word


def period_profile(bundle: dict, mahadasha: str, antardasha: Optional[str] = None, start: Optional[str] = None,
                   now: Optional[datetime] = None) -> dict:
    """Why a Dasha period is read the way it is. The lord's lordship, placement, relationships and divisional strength."""
    now = now or datetime.now(timezone.utc)
    c, d = bundle["analysis"], bundle["dasha"]
    mds = [m for m in d["mahadashas"] if m["lord"] == mahadasha and (start is None or antardasha or m["start"] == start)]
    if not mds:
        raise ValueError("No such Mahadasha in this chart.")
    md = mds[0]
    ad = None
    if antardasha:
        ad = next((a for a in md["antardashas"] if a["lord"] == antardasha), None)
        if ad is None:
            raise ValueError("No such Antardasha in this Mahadasha.")
    span = ad or md
    s, e_ = datetime.fromisoformat(span["start"]), datetime.fromisoformat(span["end"])
    status = "Past" if e_ <= now else "Current" if s <= now else "Ahead"

    def lord_points(name: str, level: str) -> list[str]:
        p, pts = c["planets"][name], []
        pts.append(f"{name} sits in the {_ordinal(p['house'])} house in {p['sign']}"
                   + (f", in {_a(p['dignity']['status'])}" if name in PLANETS else "")
                   + (f", and is {_condition(p).lower().replace('vargottama', 'Vargottama')}" if _condition(p) != "None" else "") + ".")
        if name in PLANETS:
            owned = p["owns_houses"]
            pts.append(f"It rules the {_join([_ordinal(h) for h in owned])} house{'s' if len(owned) > 1 else ''}, so its {level} brings forward {_join([R.HOUSE_PLAIN[h] for h in owned])}, "
                       f"and plays them out through the {_ordinal(p['house'])} house, {R.HOUSE_PLAIN[p['house']]}.")
            pts.append(f"For this Lagna it is {p['functional']['label']}. {p['functional']['reason']}")
        else:
            dp = c["planets"][p["dispositor"]]
            pts.append(f"{name} rules no house. Its {level} is read through its sign lord {p['dispositor']}, placed in the {_ordinal(dp['house'])} house, and through the {_ordinal(p['house'])} house it occupies, {R.HOUSE_PLAIN[p['house']]}.")
        if p["conjunct"]:
            pts.append(f"It shares its sign with {_join(p['conjunct'])}, whose significations are drawn into the period.")
        if p["aspected_by"]:
            pts.append(f"It receives the aspect of {_join(p['aspected_by'])}.")
        pts.append(f"In the Navamsa it is in {p['navamsa_sign']}" + (f", in {_a(p['navamsa_dignity']['status'])}" if name in PLANETS else "")
                   + (". It is Vargottama, which is read as added strength." if p["vargottama"] else "."))
        yogas = [r["name"] for r in bundle["rules"] if r["kind"] == "yoga" and name in r["chart_facts"]]
        if yogas:
            pts.append(f"It takes part in {_join(yogas)}, which tradition expects to show most in its own periods.")
        return pts

    blocks = [{"heading": f"{mahadasha}, the Mahadasha lord", "points": lord_points(mahadasha, "Mahadasha")}]
    if ad and antardasha != mahadasha:
        blocks.append({"heading": f"{antardasha}, the Antardasha lord", "points": lord_points(antardasha, "Antardasha")})
        pm, pa = c["planets"][mahadasha], c["planets"][antardasha]
        gap = (pa["house"] - pm["house"]) % 12 + 1
        rel = [f"{mahadasha} and {antardasha} are {_relation(mahadasha, antardasha)}.",
               f"{antardasha} sits in the {_ordinal(gap)} house counted from {mahadasha}. "
               + ("Tradition reads a 6th, 8th or 12th position between the two lords as friction between their agendas." if gap in (6, 8, 12)
                  else "Tradition reads a 1st, 5th, 9th, 4th, 7th or 10th position between the two lords as cooperation." if gap in (1, 4, 5, 7, 9, 10)
                  else "Tradition reads this position between the two lords as neither close nor opposed.")]
        blocks.append({"heading": "How the two lords relate", "points": rel})
    elif ad:
        blocks.append({"heading": "Mahadasha and Antardasha lord are the same", "points": [
            f"The first Antardasha of every Mahadasha belongs to the Mahadasha lord itself. Tradition reads it as the period that sets the tone for the {mahadasha} years."]})

    touched = []
    for name in ([mahadasha] + ([antardasha] if ad and antardasha != mahadasha else [])):
        for a in _areas_for(c, name):
            touched.append([a["label"], name, a["why"].capitalize()])
    tables = [{"title": "Life areas this period brings forward", "columns": ["Area", "Through", "Why"], "rows": touched,
               "note": "An area is listed when a period lord rules one of its houses, sits in one, or is its natural significator."}]

    if not ad:
        rows = []
        for a in md["antardashas"]:
            a_s, a_e = datetime.fromisoformat(a["start"]), datetime.fromisoformat(a["end"])
            if a_e <= datetime.fromisoformat(d["birth"]):
                continue
            rows.append([a["lord"], _day(a["start"]), _day(a["end"]), f"{R.age_at(bundle, a['start']):g} to {R.age_at(bundle, a['end']):g}",
                         "Past" if a_e <= now else "Now" if a_s <= now else "Ahead"])
        tables.append({"title": f"Antardashas within {mahadasha} Mahadasha", "columns": ["Antardasha", "From", "To", "Age", "Status"], "rows": rows, "note": ""})

    limits = ["A period is read from its lords' place in the birth chart. It marks emphasis, not events, and dates are calculated boundaries.",
              "Transits and the finer Pratyantardasha modify a period and are not weighed in this explanation.",
              f"Dates use a year of {d['year_days']} days. Other programs use other year lengths and can differ by a few days."]
    title = f"{mahadasha} Mahadasha" + (f", {antardasha} Antardasha" if ad else "")
    return {"title": title, "status": status, "start": span["start"], "end": span["end"],
            "age_from": R.age_at(bundle, span["start"]), "age_to": R.age_at(bundle, span["end"]),
            "dates": f"{_day(span['start'])} to {_day(span['end'])}", "blocks": blocks, "tables": tables, "limits": limits}


def time_sensitivity(birth: BirthInput, config: CalculationConfig, engine: Optional[EphemerisEngine] = None,
                     minutes: tuple = (5, 15, 30)) -> dict:
    """What changes if the birth time is off by a few minutes. Each row is a real recalculation."""
    base = calculate_birth_identity(birth, config, engine)
    start = datetime.combine(birth.birth_date, birth.birth_time)

    def snap(rec) -> dict:
        return {"lagna": rec.lagna.rashi, "navamsa_lagna": RASHIS[varga_sign(rec.lagna.longitude, 9)][0],
                "nakshatra": rec.grahas["Moon"].nakshatra, "pada": rec.grahas["Moon"].pada, "rashi": rec.grahas["Moon"].rashi}

    here, rows, stable, held = snap(base), [], {"lagna": None, "navamsa_lagna": None, "nakshatra": None, "pada": None}, 0
    for m in minutes:
        changed = set()
        for sign in (-1, 1):
            t = start + timedelta(minutes=sign * m)
            try:
                other = snap(calculate_birth_identity(replace(birth, birth_date=t.date(), birth_time=t.time()), config, engine))
            except Exception:                         # a clock change inside the window. That shift is simply not tested
                continue
            changed |= {k for k in here if other[k] != here[k]}
        for k in stable:
            if stable[k] is None and k in changed:
                stable[k] = m
        if stable["lagna"] is None:
            held = m
        rows.append([f"{m} minutes either way",
                     "Changes" if "lagna" in changed else "Same", "Changes" if "navamsa_lagna" in changed else "Same",
                     "Changes" if ({"nakshatra", "rashi"} & changed) else "Same", "Changes" if "pada" in changed else "Same"])
    lagna_deg = base.lagna.degrees_in_rashi
    edge = min(lagna_deg, 30 - lagna_deg)
    notes = [f"The Lagna is at {lagna_deg:.1f}° of {base.lagna.rashi}, {edge:.1f}° from the nearest sign boundary. It moves about 1° every 4 minutes."]
    if stable["lagna"]:
        notes.append((f"The Lagna sign holds if the time is off by up to {held} minutes and changes somewhere before {stable['lagna']} minutes. " if held
                      else f"The Lagna sign changes if the time is off by {stable['lagna']} minutes or less. ")
                     + "Every house is counted from the Lagna, so check the recorded birth time carefully.")
    else:
        notes.append(f"The Lagna sign stays {base.lagna.rashi} across the whole 30 minute range tested.")
    notes.append("Janma Rashi and Nakshatra come from the Moon, which moves about 1° in 2 hours, so they are the least sensitive."
                 + (" Here the Nakshatra or Pada does change inside the range tested." if stable["nakshatra"] or stable["pada"] else ""))
    notes.append("Divisional charts from D9 upward use finer slices of each sign. The D60 Lagna can change in under a minute.")
    return {"columns": ["If the birth time is off by", "Lagna", "Navamsa Lagna", "Janma Rashi or Nakshatra", "Pada"], "rows": rows, "notes": notes,
            "sensitive": ["Lagna and every house", "Divisional chart Lagnas, most of all D16 to D60", "The Moon's Pada when the Moon is near a Pada boundary",
                          "Dasha dates, by about 1.5 to 5 days for each minute of birth time, depending on the first Dasha lord"],
            "not_sensitive": ["The signs of Saturn, Jupiter, Rahu and Ketu", "The Sun's sign, except near a monthly sign change", "Janma Rashi, except near a sign boundary"]}
