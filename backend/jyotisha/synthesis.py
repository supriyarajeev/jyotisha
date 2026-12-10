"""How one life area is read. The main factors are weighed by how they interact. They are not counted.

Order of weight, from most to least.
  1. The lord of the area's house. Its placement and its own condition are read together.
  2. Influences on the house itself, by occupation and aspect.
  3. The natural significator, a planet that stands for the subject in every chart.
  4. The relevant divisional chart and any audited yoga, as confirmation or qualification only.

A house being occupied or empty is not read as good or bad. A good house does not make up for a weak planet, and a strong
planet is not undone by a demanding house. Where the main factors disagree the label is Mixed. Cancellation rules such as
Neecha Bhanga are not applied, because their conditions are not evaluated by this engine. No number is produced or shown.
"""
from __future__ import annotations

from typing import Optional

from .analysis import DUSTHANAS, KENDRAS, PLANETS, TRIKONAS, UPACHAYAS
from .reading import HOUSE_PLAIN
from .vargas import VARGAS
from .zodiac import RASHIS

VERSION = "4"                                   # interpretation rules version. 3 counted factors. 4 weighs them
GOOD = {"Jupiter": "goodwill and steady growth", "Venus": "ease and supportive relationships", "Mercury": "clear thinking and good advice", "Moon": "care and emotional support"}
HARD = {"Saturn": "delay and added responsibility", "Mars": "heat and friction", "Sun": "pride or strain with authority", "Rahu": "restlessness and unconventional turns",
        "Ketu": "detachment and sudden changes", "Moon": "changeable moods", "Mercury": "scattered attention"}
STANDS = {"Sun": "the father, authority and vitality", "Moon": "the mother, the mind and emotional comfort", "Mars": "courage, drive and siblings", "Mercury": "learning, speech and skill",
          "Jupiter": "wisdom, teachers, children and good fortune", "Venus": "love, marriage and comfort", "Saturn": "work, discipline and endurance",
          "Rahu": "ambition and foreign or unconventional paths", "Ketu": "detachment and inner life"}
# What question each area answers. Areas that share planets still answer different questions.
FOCUS = {
    "health": "your constitution and how readily you recover", "career": "the work you do and how it is recognised", "wealth": "what you earn and what you manage to keep",
    "marriage": "lasting, committed partnership", "love": "romance and how affection is given and returned", "children": "children and the experience of parenthood",
    "education": "how you learn and what study brings", "home": "where you live and what you own there", "parents": "your bond with your parents and family",
    "courage": "your initiative and your relations with siblings", "friends": "your circle and what comes through it", "fortune": "timely help, mentors and openings",
    "obstacles": "how setbacks arise and how you get past them", "foreign": "travel and life away from your place of birth", "spirituality": "your inner life and what gives it meaning",
}
NOUN = {"health": "health and vitality", "career": "career", "wealth": "finances", "marriage": "marriage", "love": "love and romance", "children": "children",
        "education": "learning", "home": "home and property", "parents": "parents and family", "courage": "initiative and siblings", "friends": "friendships and gains",
        "fortune": "fortune and guidance", "obstacles": "handling setbacks", "foreign": "travel and foreign links", "spirituality": "inner life"}
RANK = {"firm": 3, "moderate": 2, "qualified": 1, "weak": 0}
from .sources import PRINCIPLES as _P
PRINCIPLES = [p["statement"] for k, p in _P.items() if k != "P_WEIGHING"]       # printed once in the full report


def _o(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _n(p: str, start: bool = False) -> str:
    """The Sun and the Moon take an article in running text."""
    return (("The " if start else "the ") + p) if p in ("Sun", "Moon") else p


def _deg(e: dict) -> str:
    return e["degrees_dms"].split("'")[0] + "′"


def _join(xs) -> str:
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _combine(verdicts: list[str]) -> str:
    if not verdicts:
        return "moderate"
    r = [RANK[v] for v in verdicts]
    if max(r) - min(r) >= 2:
        return "qualified"                       # the lords disagree, so neither carries the area alone
    return min(verdicts, key=RANK.get)


def condition(c: dict, name: str, target: Optional[int] = None) -> dict:
    """A planet's placement and its own state, and what the two amount to together."""
    e = c["planets"][name]
    st = e["dignity"]["strength"] if name in PLANETS else 0
    combust = bool((e.get("combust") or {}).get("is_combust"))
    severe = st == -3                                              # debilitation is the heavier weakness. Combustion alone is a qualification
    state = "strained" if (severe or combust) else "strong" if st >= 2 else "comfortable" if st == 1 else "uneasy" if st < 0 else "average"
    h = e["house"]
    place = "well" if (h in KENDRAS or h in TRIKONAS) else "difficult" if (h in DUSTHANAS and target not in DUSTHANAS) else "moderate"
    if state in ("strong", "comfortable"):
        verdict = "firm" if place != "difficult" else "qualified"
    elif state == "average":
        verdict = "firm" if place == "well" else "weak" if place == "difficult" else "moderate"
    elif state == "uneasy":
        verdict = "weak" if place == "difficult" else "moderate"
    else:
        verdict = "weak" if (place == "difficult" or (severe and place != "well")) else "qualified"
    return {"planet": name, "house": h, "sign": e["sign"], "status": e["dignity"]["status"], "strength": st, "combust": combust, "debilitated": st == -3,
            "retrograde": bool(e.get("retrograde")), "state": state, "place": place, "verdict": verdict, "target": target}


def _state_words(k: dict, well_note: bool = True) -> str:
    p = _n(k["planet"], True)
    out = []
    if k["debilitated"]:
        out.append(f"{p} is in {k['sign']}, the sign where it is weakest (debilitation), which limits how fully it can deliver")
    elif k["strength"] < 0:
        out.append(f"{p} is in {k['sign']}, an unfriendly sign, which adds some friction")
    elif k["strength"] >= 2:
        out.append(f"{p} is in {k['sign']}, a sign where it is strong, so it has the capacity to deliver")
    elif k["strength"] == 1:
        out.append(f"{p} is in {k['sign']}, a friendly sign, which is a comfortable footing")
    if k["combust"]:
        out.append(("it is also" if out else f"{p} is") + " close to the Sun, a condition traditionally called combustion, which "
                   + ("qualifies the otherwise supportive placement" if (k["place"] == "well" and well_note) else "dims its strength"))
    return ". ".join(s[0].upper() + s[1:] for s in out) + ("." if out else "")


def _lord_text(k: dict, h: int) -> str:
    p, x = _n(k["planet"], True), k["house"]
    where = "that same house" if x == h else f"the {_o(x)} house, the area of {HOUSE_PLAIN[x]}"
    s = f"{p}, the planet governing your {_o(h)} house of {HOUSE_PLAIN[h]}, is placed in {where}."
    if k["place"] == "well":
        s += " That is one of the supportive positions in a chart."
    elif k["place"] == "difficult":
        s += " That is one of the more demanding positions in a chart."
    st = _state_words(k)
    if st:
        s += (" However, " + st) if (k["state"] == "strained" and k["place"] == "well") else " " + st
    s += {"firm": " Position and condition agree, so the planet responsible for this area stands on firm ground.",
          "moderate": (" On balance this is a middling position, so the other factors carry more of the reading." if k["state"] == "uneasy"
                       else " Nothing here is especially strong or weak, so the other factors carry more of the reading."),
          "weak": " Both its position and its condition ask for effort, so this is the part of the picture that needs most care."}.get(k["verdict"], "")
    if k["verdict"] == "qualified":
        s += (" The position helps while the planet's own condition holds it back, so the support is real but does not come without effort." if k["place"] == "well"
              else " A capable planet in a demanding position. It has the strength to carry the strain, though results may come by a longer road." if k["place"] == "difficult"
              else " Its condition holds it back somewhat, so the help it gives comes with limits.")
    return s


def _house_influence(c: dict, h: int, skip: set, noun: str) -> tuple[str, list[str], list[str], list[str]]:
    """Verdict for the house, sentences for the reader, and short phrases for the for and against sides."""
    hs = c["houses"][str(h)]
    ben, mal = set(c["benefics"]), set(c["malefics"])
    plus, minus, text, good, hard = [], [], [], [], []
    for o in hs["occupants"]:
        if o in skip and o not in ben:
            continue                             # read in its own right as a lord or significator of this area. Schools differ on a significator in its own house
        if o in ben:
            plus.append(f"{_n(o)} in the {_o(h)} house")
            good.append(f"{_n(o, True)} sits in the {_o(h)} house itself, which is read as a helpful presence for {noun}, bringing {GOOD.get(o, 'support')}.")
        elif h in UPACHAYAS:
            plus.append(f"{o}'s drive in the {_o(h)} house")
            good.append(f"{_n(o, True)} sits in the {_o(h)} house. It is a demanding planet, but the {_o(h)} is a house that improves with effort, so for {noun} it is read as productive drive.")
        else:
            minus.append(f"{_n(o)} in the {_o(h)} house")
            hard.append(f"{_n(o, True)} sits in the {_o(h)} house and brings {HARD.get(o, 'pressure')} to matters of {noun}.")
    for p in hs["aspected_by"]:
        frm = c["planets"][p]["house"]
        if p in ben:
            plus.append(f"the aspect of {p} on the {_o(h)} house")
            good.append(f"{_n(p, True)} looks onto the {_o(h)} house from the {_o(frm)} house (an aspect), which is read as protection for {noun}.")
        elif p in ("Saturn", "Mars"):
            minus.append(f"the influence of {p} on the {_o(h)} house")
            hard.append(f"{p} also influences the {_o(h)} house from the {_o(frm)} house. For {noun} this adds another consideration, {HARD[p]}.")
    verdict = "both" if plus and minus else "helped" if plus else "pressured" if minus else "quiet"
    return verdict, (good, hard), plus, minus


def _karaka_text(k: dict, first: bool, in_area: bool, noun: str) -> str:
    p = k["planet"]
    lead = (f"{_n(p, True)} is read alongside for {noun}, as the natural significator of {STANDS[p]} in every chart. In yours it is in the {_o(k['house'])} house"
            if first else f"{_n(p, True)}, a second significator for {noun}, is in the {_o(k['house'])} house")
    if in_area:
        lead += ", the very house of this area"
    if k["verdict"] == "qualified":
        tail = (", a supportive position, though the planet itself is under strain." if k["place"] == "well" else ", a demanding position, though the planet itself is strong.")
    else:
        tail = {"firm": ", well placed and in good condition.", "moderate": ", in an ordinary position.", "weak": ", under strain."}[k["verdict"]]
    st = _state_words(k, well_note=False)
    return lead + tail + (" " + st if st and k["verdict"] in ("qualified", "weak") else "")


def classify(lord: str, house: str, karaka: Optional[str], confirms: bool, tempers: bool, yoga_for: bool, yoga_against: bool) -> str:
    """The label, from how the main factors stand together. Returns one of the engine's four categories."""
    k = karaka or "moderate"
    backing = house == "helped" or k == "firm" or confirms or yoga_for
    strain = house in ("pressured", "both") or k in ("weak", "qualified") or tempers or yoga_against
    if lord == "firm":
        if house in ("helped", "quiet") and k in ("firm", "moderate") and not tempers and not yoga_against and backing:
            return "Strong traditional support"
        return "Mixed indications" if (house == "pressured" and k == "weak") else "Moderate traditional support"
    if lord == "moderate":
        if backing and not (house == "pressured" or k == "weak" or tempers):
            return "Moderate traditional support"
        if house == "pressured" and k == "weak" and not backing:
            return "Limited traditional support"
        return "Mixed indications"
    if lord == "qualified":
        if house == "helped" and k in ("firm", "moderate") and not tempers and not yoga_against:
            return "Moderate traditional support"
        if house == "pressured" and k == "weak" and not backing:
            return "Limited traditional support"
        return "Mixed indications"
    # the house lord is weak
    if house == "helped" and k == "firm":
        return "Mixed indications"
    return "Limited traditional support" if strain and not (house == "helped" or k == "firm") else "Mixed indications"


def read(bundle: dict, area: dict, key: str, rules: list[dict]) -> dict:
    c = bundle["analysis"]
    lords, parts, plus, minus, house_verdicts = [], [], [], [], []
    infl_good, infl_hard, lord_parts, karaka_parts = [], [], [], []
    used: list[str] = ["P_LORD_FIRST"]          # the principles this reading actually applied, in the order first used
    facts: list[str] = []                       # the chart facts it rested on

    def use(pid: str) -> None:
        if pid not in used:
            used.append(pid)
    houses_reason, planets_reason, influences_reason, varga_reason = [], [], [], []
    described: set[str] = set()
    own = {c["houses"][str(h)]["lord"] for h in area["houses"]} | set(area["karakas"])

    for i, h in enumerate(area["houses"]):
        hs = c["houses"][str(h)]
        k = condition(c, hs["lord"], h)
        lords.append(k)
        if k["place"] != "moderate":
            use("P_HOUSE_CLASS")
        if k["state"] != "average":
            use("P_DIGNITY")
        described.add(hs["lord"])
        parts.append((_lord_text(k, h) + (f" In this area it is read for {FOCUS[key]}." if i == 0 else f" It is read here as a second voice on {NOUN[key]}.")) if i == 0 or hs["lord"] != c["houses"][str(area["houses"][0])]["lord"] else
                     f"{_n(hs['lord'], True)} also governs your {_o(h)} house of {HOUSE_PLAIN[h]}, so the same placement speaks for that house too.")
        hv, text, p_, m_ = _house_influence(c, h, own, NOUN[key])
        house_verdicts.append(hv)
        if text[0] or text[1]:
            use("P_INFLUENCE")
        infl_good += text[0]
        infl_hard += text[1]
        lord_parts.append(parts.pop())
        plus += p_
        minus += m_
        (plus if k["verdict"] == "firm" else minus if k["verdict"] == "weak" else []).append(
            f"{'a well placed' if k['verdict'] == 'firm' else 'a strained'} {_o(h)} lord, {k['planet']}")
        if k["verdict"] == "qualified":
            plus.append(f"the {'supportive position' if k['place'] == 'well' else 'strength'} of {k['planet']}")
            minus.append(f"the {'weakened condition' if k['place'] == 'well' else 'demanding position'} of {k['planet']}")
        e = c["planets"][k["planet"]]
        houses_reason.append(f"The {_o(h)} house falls in {hs['sign']}. Its lord {k['planet']} is at {_deg(e)} {e['sign']} in the {_o(e['house'])} house, {e['dignity']['status']}"
                             + (f", combust ({e['combust']['separation']:.1f}° from the Sun)" if k["combust"] else "") + (", retrograde" if k["retrograde"] else "")
                             + (f", conjunct {_join(e['conjunct'])}" if e["conjunct"] else "") + (f", aspected by {_join(e['aspected_by'])}" if e["aspected_by"] else "") + ".")
        for o in hs["occupants"]:
            if o not in described:
                oe = c["planets"][o]
                planets_reason.append(f"{_n(o, True)} occupies the {_o(h)} house at {_deg(oe)} {oe['sign']}, {oe['dignity']['status']}"
                                      + (", combust" if (oe.get('combust') or {}).get('is_combust') else "") + (", retrograde" if oe.get("retrograde") else "") + ".")
                described.add(o)
        if hs["aspected_by"]:
            influences_reason.append(f"The {_o(h)} house is aspected by {_join(hs['aspected_by'])}.")
        n = area["varga"]
        if n != 1 and k["planet"] in PLANETS:
            from .analysis import dignity_in_sign
            vs = bundle["vargas"][str(n)]["placements"][k["planet"]] - 1
            vd = dignity_in_sign(k["planet"], vs)
            if n == 2:
                varga_reason.append(f"Hora (D2): {k['planet']} is in the {'Sun' if vs == 4 else 'Moon'}'s half.")
            else:
                varga_reason.append(f"{VARGAS[n][0]} (D{n}): the {_o(h)} lord {k['planet']} is in {RASHIS[vs][0]}, {vd['status']}."
                                    + (" This confirms the birth chart." if vd["strength"] >= 2 else " This tempers the birth chart." if vd["strength"] == -3 else ""))
                k["varga"] = "confirms" if vd["strength"] >= 2 else "tempers" if vd["strength"] == -3 else ""
                if k["varga"]:
                    use("P_VARGA")

    karakas = []
    for name in area["karakas"]:
        if name in {k["planet"] for k in lords}:
            continue                                                  # already read as a house lord. It is not counted twice
        k = condition(c, name)
        karakas.append(k)
        use("P_KARAKA")
        if len(karakas) <= 2:
            if k["place"] != "moderate":
                use("P_HOUSE_CLASS")
            if k["state"] != "average":
                use("P_DIGNITY")
        told = len(karakas) <= 2
        if told:
            karaka_parts.append(_karaka_text(k, first=len(karakas) == 1, in_area=k["house"] in area["houses"], noun=NOUN[key]))
        if name not in described:
            e = c["planets"][name]
            planets_reason.append(f"{_n(name, True)}, natural significator, is at {_deg(e)} {e['sign']} in the {_o(e['house'])} house, {e['dignity']['status']}"
                                  + (", combust" if k["combust"] else "") + (", retrograde" if k["retrograde"] else "") + (f", conjunct {_join(e['conjunct'])}" if e["conjunct"] else "") + ".")
            described.add(name)
        if not told:
            continue                                                  # listed in the reasoning. Not brought into the summary sentence
        if k["verdict"] == "firm":
            plus.append(f"a well placed {name}")
        elif k["verdict"] == "weak":
            minus.append(f"{_n(name)} under strain")
        elif k["debilitated"] or k["combust"]:
            minus.append(f"a {'debilitated' if k['debilitated'] else 'combust'} {name}")

    lord_v = _combine([k["verdict"] for k in lords])
    kar_v = _combine([k["verdict"] for k in karakas[:2]]) if karakas else None
    hv = ("both" if ("pressured" in house_verdicts and "helped" in house_verdicts) or "both" in house_verdicts
          else "pressured" if "pressured" in house_verdicts else "helped" if "helped" in house_verdicts else "quiet")
    confirms = any(k.get("varga") == "confirms" for k in lords)
    tempers = any(k.get("varga") == "tempers" for k in lords)
    y_for = [r for r in rules if r["polarity"] == "supporting"]
    y_against = [r for r in rules if r["polarity"] == "opposing"]
    cat = classify(lord_v, hv, kar_v, confirms, tempers, bool(y_for), bool(y_against))
    for r in y_for:
        plus.append(r["name"])
    for r in y_against:
        minus.append(r["name"])
    for r in rules:
        influences_reason.append(f"{r['name']} is present. {r['chart_facts']}")

    def some(xs, n=3):
        seen = []
        for x in xs:
            if x not in seen:
                seen.append(x)
        return _join(seen[:n])

    close = {"Strong traditional support": f"Taken together, the main factors point the same way, which is why {FOCUS[key]} reads as well supported in your chart.",
             "Moderate traditional support": f"Taken together, for {NOUN[key]} the support carries more weight than the qualifications" + (f", though {some(minus, 2)} remain{'s' if len(set(minus)) == 1 else ''} part of the picture." if minus else "."),
             "Mixed indications": (f"Taken together, the indications for {NOUN[key]} pull in different directions, with {some(plus, 2)} on one side and {some(minus, 2)} on the other. The fair reading is a mixed one."
                                   if plus and minus else f"Taken together, nothing here is decisive either way for {NOUN[key]}, so the fair reading is a mixed one."),
             "Limited traditional support": "Taken together, the main factors lean towards effort and patience where " + FOCUS[key] + " is concerned. That describes emphasis. It is not a fixed outcome."}[cat]
    basis = (f"The label rests on the house lord first ({lord_v}), then on influences on the house ({hv}), then on the natural significator ({kar_v or 'none separate from the lord'})"
             + (", with the divisional chart confirming" if confirms else ", with the divisional chart tempering" if tempers else "")
             + ". Factors are weighed by how they interact. They are not counted, and no cancellation rule such as Neecha Bhanga is applied.")

    reasoning = [{"heading": "Houses and their lords", "points": houses_reason},
                 {"heading": "Planetary placements and conditions", "points": planets_reason},
                 {"heading": "Supporting and qualifying influences", "points": influences_reason
                  + ([f"For this area: {some(plus, 6)}."] if plus else []) + ([f"Qualifying it: {some(minus, 6)}."] if minus else [])},
                 {"heading": "Divisional chart evidence", "points": varga_reason}]
    use("P_WEIGHING")
    facts = houses_reason + planets_reason + [x for x in influences_reason if x.startswith("The ")] + varga_reason
    provenance = {"chart_facts": facts, "principles": used, "rules": [r["rule_id"] for r in rules],
                  "conditions_met": {r["rule_id"]: r["chart_facts"] for r in rules},
                  "considered_against": list(dict.fromkeys(minus)), "considered_for": list(dict.fromkeys(plus)),
                  "not_applied": ["Neecha Bhanga and other cancellation rules. Their conditions are not evaluated by this engine."],
                  "derivation": basis, "verified_sources": []}
    parts = lord_parts + infl_good + infl_hard + karaka_parts
    return {"provenance": provenance, "lord_parts": lord_parts, "karaka_parts": karaka_parts, "influence_for": infl_good, "influence_against": infl_hard, "close": close,
            "lords": lords, "karakas": karakas[:2], "yogas_for": [r["rule_id"] for r in y_for], "yogas_against": [r["rule_id"] for r in y_against],
            "category": cat, "suggests": parts + [close], "plus": plus, "minus": minus, "basis": basis,
            "reasoning": [s for s in reasoning if s["points"]], "lord": lord_v, "house": hv, "karaka": kar_v, "version": VERSION}
