"""Consultation engine. Answers questions from chart evidence and the rule library.

No language model is involved. A question is routed to a topic by keywords,
evidence is assembled from calculated facts, generic Parashari principles mark
each fact as supporting or opposing, and the answer is written from templates.
Every sentence about the chart is built from a fact in the calculation record,
so the engine cannot state a position, yoga or date that was not computed.

The support category is a fixed function of the evidence counts. It describes
agreement inside the tradition. It is not a probability of any event.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

from .analysis import DUSTHANAS, GRAHAS, KENDRAS, PLANETS, TRIKONAS, UPACHAYAS, dignity_in_sign
from .dasha import running, upcoming
from .vargas import VARGAS
from .zodiac import RASHIS

INSUFFICIENT = "I do not have sufficient verified chart evidence or classical source support to make that conclusion."
GENERATED_BY = "Deterministic rule engine. No AI model was used and no data left this server."

SIGNIFIES = {
    "Sun": "the self, vitality, father and authority", "Moon": "the mind, emotions and mother",
    "Mars": "energy, courage, siblings and property", "Mercury": "intellect, speech, learning and commerce",
    "Jupiter": "wisdom, teachers, children, wealth and dharma", "Venus": "relationships, spouse, comforts and the arts",
    "Saturn": "discipline, work, service, endurance and delay", "Rahu": "ambition, foreign and unconventional matters",
    "Ketu": "detachment, spirituality and past patterns",
}
HOUSE_MEANS = {
    1: "self, body and vitality", 2: "family, speech and stored wealth", 3: "siblings, courage and effort",
    4: "home, mother, property and inner peace", 5: "children, intelligence and past merit",
    6: "work routines, service, health challenges and rivals", 7: "marriage, spouse and partnerships",
    8: "sudden change, hidden matters and longevity", 9: "fortune, father, teachers and dharma",
    10: "career, status and public action", 11: "gains, income and friends", 12: "expenses, foreign lands, retreat and liberation",
}

AREAS = {
    "career": dict(label="Career and profession", houses=(10,), support=(6, 2, 11), karakas=("Sun", "Saturn", "Mercury", "Jupiter"), varga=10,
                   words=("career", "job", "profession", "work", "promotion", "business", "employment", "boss", "office")),
    "marriage": dict(label="Marriage and spouse", houses=(7,), support=(2, 4), karakas=("Venus", "Jupiter"), varga=9,
                     words=("marriage", "marry", "marri", "spouse", "husband", "wife", "wedding", "partner", "relationship", "love")),
    "wealth": dict(label="Wealth and finances", houses=(2, 11), support=(5, 9), karakas=("Jupiter", "Venus"), varga=2,
                   words=("wealth", "money", "finance", "income", "rich", "savings", "earn", "salary", "invest", "stock", "lottery")),
    "health": dict(label="Health and vitality", houses=(1,), support=(6, 8), karakas=("Sun", "Moon"), varga=1,
                   words=("health", "vitality", "illness", "disease", "sick", "energy", "body", "fitness")),
    "education": dict(label="Education and learning", houses=(4, 5), support=(9, 2), karakas=("Mercury", "Jupiter"), varga=24,
                      words=("education", "study", "studies", "exam", "college", "university", "degree", "learning", "school", "research", "phd")),
    "children": dict(label="Children", houses=(5,), support=(9,), karakas=("Jupiter",), varga=7,
                     words=("child", "children", "kids", "son", "daughter", "progeny", "pregnan")),
    "home": dict(label="Home, property and comforts", houses=(4,), support=(2, 11), karakas=("Moon", "Mars", "Venus"), varga=4,
                 words=("home", "house", "property", "land", "vehicle", "car", "comfort", "real estate", "mother")),
    "parents": dict(label="Parents and ancestry", houses=(9, 4), support=(), karakas=("Sun", "Moon"), varga=12,
                    words=("parent", "father", "ancest", "family")),
    "courage": dict(label="Siblings, courage and effort", houses=(3,), support=(11,), karakas=("Mars",), varga=3,
                    words=("sibling", "brother", "sister", "courage", "initiative", "effort")),
    "spirituality": dict(label="Spirituality and inner life", houses=(9, 12), support=(5,), karakas=("Jupiter", "Ketu"), varga=20,
                         words=("spiritual", "moksha", "meditation", "dharma", "religion", "inner", "god", "temple")),
    "foreign": dict(label="Foreign travel and settlement", houses=(12, 9), support=(7,), karakas=("Rahu",), varga=1,
                    words=("foreign", "abroad", "travel", "overseas", "settle", "visa", "immigra", "relocat")),
    "fortune": dict(label="Fortune and opportunities", houses=(9,), support=(5, 11), karakas=("Jupiter",), varga=9,
                    words=("fortune", "luck", "opportunit", "destiny", "bhagya")),
    "friends": dict(label="Friends and gains", houses=(11,), support=(3,), karakas=("Jupiter",), varga=1,
                    words=("friend", "network", "social", "gains")),
    "obstacles": dict(label="Obstacles, delays and resilience", houses=(6, 8, 12), support=(), karakas=("Saturn",), varga=30,
                      words=("obstacle", "delay", "struggle", "difficult", "problem", "enemy", "debt", "setback", "recover")),
}

LIMITS = [
    "Astrology is a traditional system of interpretation. It is not scientifically established and nothing here is a guaranteed outcome.",
    "The rules applied are commonly taught Parashari principles. Their verse level sources have not yet been verified by a reviewer.",
    "This reading has not been reviewed by a practicing astrologer.",
]


def _ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _date(iso: str) -> str:
    d = datetime.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def category(supporting: int, opposing: int) -> str:
    """Fixed mapping from evidence counts to a qualitative support category."""
    if supporting + opposing < 3:
        return "Insufficient evidence"
    if supporting >= 4 and supporting >= 2 * opposing:
        return "Strong traditional support"
    if abs(supporting - opposing) <= 1 and min(supporting, opposing) >= 2:
        return "Mixed indications"
    if supporting > opposing:
        return "Moderate traditional support"
    if supporting == opposing:
        return "Mixed indications"
    return "Limited traditional support"


CATEGORY_RULE = ("Counts of supporting and opposing factors decide the category. Fewer than 3 factors is insufficient evidence. "
                 "At least 4 supporting and at least twice the opposing count is strong. Counts within 1 of each other with at least "
                 "2 on each side is mixed. Otherwise more supporting is moderate and more opposing is limited.")


class _Factors:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, polarity: str, text: str, principle: str) -> None:
        self.items.append({"id": f"E{len(self.items) + 1}", "polarity": polarity, "text": text, "principle": principle})

    def of(self, polarity: str) -> list[dict]:
        return [f for f in self.items if f["polarity"] == polarity]


def _planet_line(c: dict, name: str) -> str:
    e = c["planets"][name]
    bits = [f"{name} is in {e['sign']} in the {_ordinal(e['house'])} house, {e['dignity']['status']}"]
    if e.get("retrograde"):
        bits.append("retrograde")
    if e.get("combust", {}).get("is_combust"):
        bits.append("combust")
    if e["vargottama"]:
        bits.append("Vargottama")
    return ", ".join(bits)


def _judge_planet(f: _Factors, c: dict, name: str, role: str, target_house: Optional[int] = None) -> None:
    e = c["planets"][name]
    h, st = e["house"], e["dignity"]["strength"]
    if name in PLANETS:
        if st >= 2:
            f.add("supporting", f"{role} {name} is {e['dignity']['status']} in {e['sign']}.", "A planet in exaltation, Moolatrikona or its own sign gives its results with strength.")
        elif st == -3:
            f.add("opposing", f"{role} {name} is debilitated in {e['sign']}.", "A debilitated planet is traditionally read as giving its results with difficulty.")
        if e.get("combust", {}).get("is_combust"):
            f.add("opposing", f"{role} {name} is combust, {e['combust']['separation']:.1f} degrees from the Sun.", "A planet close to the Sun is traditionally read as weakened.")
    if h in KENDRAS or h in TRIKONAS:
        f.add("supporting", f"{role} {name} sits in the {_ordinal(h)} house, a {'kendra' if h in KENDRAS else 'trikona'}.", "Kendras and trikonas are the strong, supportive houses.")
    elif h in DUSTHANAS and target_house not in DUSTHANAS:
        f.add("opposing", f"{role} {name} sits in the {_ordinal(h)} house, a dusthana.", "The 6th, 8th and 12th houses are traditionally read as places of strain.")
    else:
        f.add("neutral", f"{role} {name} sits in the {_ordinal(h)} house.", "Placement outside the kendras, trikonas and dusthanas is read as moderate.")


def area_reading(bundle: dict, key: str, now: Optional[datetime] = None) -> dict:
    a, c = AREAS[key], bundle["analysis"]
    f = _Factors()
    relevant: set[str] = set(a["karakas"])

    for h in a["houses"]:
        hs = c["houses"][str(h)]
        lord = hs["lord"]
        relevant.add(lord)
        relevant.update(hs["occupants"])
        f.add("neutral", f"The {_ordinal(h)} house ({HOUSE_MEANS[h]}) falls in {hs['sign']}. Its lord is {lord}.", "Each house is judged by its sign, its lord, its occupants and the aspects it receives.")
        for o in hs["occupants"]:
            if o in c["benefics"]:
                f.add("supporting", f"Natural benefic {o} occupies the {_ordinal(h)} house.", "A natural benefic in a house supports its affairs.")
            elif h in UPACHAYAS:
                f.add("supporting", f"Natural malefic {o} occupies the {_ordinal(h)} house, an upachaya house.", "Malefics in the 3rd, 6th, 10th and 11th houses are traditionally read as productive.")
            else:
                f.add("opposing", f"Natural malefic {o} occupies the {_ordinal(h)} house.", "A natural malefic in a house is traditionally read as pressure on its affairs.")
        for p in hs["aspected_by"]:
            if p in c["benefics"]:
                f.add("supporting", f"{p} aspects the {_ordinal(h)} house.", "The aspect of a natural benefic supports a house.")
            elif p in ("Saturn", "Mars"):
                f.add("opposing", f"{p} aspects the {_ordinal(h)} house.", "The aspect of Saturn or Mars is traditionally read as pressure or delay.")
        _judge_planet(f, c, lord, f"The {_ordinal(h)} lord", h)
        if a["varga"] != 1 and lord in PLANETS:
            n = a["varga"]
            vs = bundle["vargas"][str(n)]["placements"][lord] - 1
            vd = dignity_in_sign(lord, vs)
            if n == 2:
                f.add("neutral", f"In the Hora chart (D2) the {_ordinal(h)} lord {lord} is in the {'Sun' if vs == 4 else 'Moon'}'s Hora.", "The Hora chart divides planets between the Sun's and the Moon's halves.")
            elif vd["strength"] >= 2:
                f.add("supporting", f"In the {VARGAS[n][0]} chart (D{n}) the {_ordinal(h)} lord {lord} is {vd['status']} in {RASHIS[vs][0]}.", "Strength repeated in the relevant divisional chart confirms the indication.")
            elif vd["strength"] == -3:
                f.add("opposing", f"In the {VARGAS[n][0]} chart (D{n}) the {_ordinal(h)} lord {lord} is debilitated in {RASHIS[vs][0]}.", "Weakness in the relevant divisional chart tempers the indication.")
            else:
                f.add("neutral", f"In the {VARGAS[n][0]} chart (D{n}) the {_ordinal(h)} lord {lord} is in {RASHIS[vs][0]}, {vd['status']}.", "The relevant divisional chart refines the Rashi chart.")

    lords = {c["houses"][str(h)]["lord"] for h in a["houses"]}
    for k in a["karakas"]:
        if k not in lords:
            _judge_planet(f, c, k, "The significator")

    rules = [r for r in bundle["rules"] if key in r["areas"] or (key == "general" and "general" in r["areas"])]
    for r in rules:
        f.add(r["polarity"], f"{r['name']} is present. {r['chart_facts']}", r["traditional_result"])

    sup, opp = f.of("supporting"), f.of("opposing")
    cat = category(len(sup), len(opp))

    run = running(bundle["dasha"], now)
    timing, active = [], []
    if run:
        for lvl in ("mahadasha", "antardasha", "pratyantardasha"):
            lord = run[lvl]["lord"]
            if lord in relevant:
                active.append(f"{lord} ({lvl})")
        cur = f"The running period is {run['mahadasha']['lord']} Mahadasha, {run['antardasha']['lord']} Antardasha, {run['pratyantardasha']['lord']} Pratyantardasha."
        timing.append(cur)
        if active:
            timing.append(f"Of these, {', '.join(active)} is directly connected to this area as a house lord, occupant or significator, so tradition treats the present period as active for it.")
        else:
            timing.append("None of the running period lords is a house lord, occupant or significator for this area, so tradition does not treat the present period as specially active for it.")
    windows = [u for u in upcoming(bundle["dasha"], now, 5.0) if not u["is_current"] and (u["antardasha"] in relevant or u["mahadasha"] in relevant)]
    for u in windows[:4]:
        which = u["antardasha"] if u["antardasha"] in relevant else u["mahadasha"]
        timing.append(f"{u['mahadasha']} Mahadasha, {u['antardasha']} Antardasha runs from {_date(u['start'])} to {_date(u['end'])}. {which} is connected to this area.")
    if not windows:
        timing.append("No Antardasha in the next 5 years is ruled by a planet directly connected to this area.")

    return {"key": key, "label": a["label"], "factors": f.items, "supporting": sup, "opposing": opp, "category": cat,
            "rules": rules, "timing": timing, "relevant_planets": sorted(relevant), "varga": a["varga"]}


def _direct(label: str, r: dict) -> str:
    cat, s, o = r["category"], r["supporting"], r["opposing"]
    if cat == "Insufficient evidence":
        return f"For {label.lower()}, the chart gives too few clear factors either way. {INSUFFICIENT}"
    lead = {
        "Strong traditional support": f"For {label.lower()}, the traditional indications in this chart are strongly supportive.",
        "Moderate traditional support": f"For {label.lower()}, the traditional indications in this chart lean supportive, with some tempering factors.",
        "Mixed indications": f"For {label.lower()}, the chart shows mixed indications. Supportive and straining factors are close to balanced.",
        "Limited traditional support": f"For {label.lower()}, the straining factors outnumber the supportive ones in this chart, so tradition would expect results to need more effort.",
    }[cat]
    tail = f" {len(s)} supporting and {len(o)} opposing factors were found."
    if s:
        tail += f" The clearest support. {s[0]['text']}"
    if o:
        tail += f" The clearest strain. {o[0]['text']}"
    return lead + tail


def _area_answer(bundle: dict, key: str, depth: str, focus: str, now) -> dict:
    r = area_reading(bundle, key, now)
    label = r["label"]
    sections = []

    def items(fs, with_principle):
        return [f"{x['text']} {('Principle. ' + x['principle']) if with_principle else ''}".strip() for x in fs]

    wp = depth in ("expert", "teach")
    if focus == "against":
        sections.append({"title": "What argues against a favourable reading", "items": items(r["opposing"], True) or ["No opposing factor was found for this area."]})
        sections.append({"title": "What supports it", "items": items(r["supporting"], False) or ["No supporting factor was found."]})
    elif focus == "rules":
        sections.append({"title": "Rules applied", "items": [f"{x['name']}. Condition. {x['condition']} Chart facts. {x['chart_facts']} Status. {x['verification_status']}. {x['source_note']}" for x in r["rules"]] or ["No named yoga in the library applies to this area in this chart."]})
        sections.append({"title": "General principles used", "items": sorted({x["principle"] for x in r["factors"]})})
        sections.append({"title": "How the category is decided", "items": [CATEGORY_RULE]})
    else:
        if depth == "simple":
            sections.append({"title": "In favour", "items": items(r["supporting"][:3], False) or ["No clear supporting factor."]})
            sections.append({"title": "Against", "items": items(r["opposing"][:3], False) or ["No clear opposing factor."]})
            sections.append({"title": "Timing", "items": r["timing"][:2]})
        else:
            sections.append({"title": "Chart evidence", "items": items([x for x in r["factors"] if x["polarity"] == "neutral"], wp)})
            sections.append({"title": "Supporting factors", "items": items(r["supporting"], wp) or ["None found."]})
            sections.append({"title": "Contradictory factors", "items": items(r["opposing"], wp) or ["None found."]})
            sections.append({"title": "Dasha timing", "items": r["timing"]})
            n = r["varga"]
            if n != 1:
                v = bundle["vargas"][str(n)]
                sections.append({"title": f"Relevant divisional chart, {v['name']} (D{n})", "items": [v["method"]] + ([v["birth_time_warning"]] if "birth_time_warning" in v else [])})
            sections.append({"title": "Synthesis", "items": [
                f"{len(r['supporting'])} supporting factors against {len(r['opposing'])} opposing factors gives the category {r['category']}.",
                "A single factor never decides an area. Supporting factors show where results come more easily and opposing factors show where effort or delay is traditionally expected.",
                "Periods ruled by the planets listed under timing are when tradition expects these indications to be most active.",
            ]})
            if depth in ("expert", "teach"):
                sections.append({"title": "How the category is decided", "items": [CATEGORY_RULE]})
            if depth == "teach":
                sections.append({"title": "How an astrologer reasons about this area", "items": [
                    f"First find the houses that govern the matter. Here these are {', '.join(_ordinal(h) for h in AREAS[key]['houses'])}.",
                    "Then judge the lord of each house by the house it sits in, its dignity, and whether it is combust or retrograde.",
                    "Then note the planets in the house and the planets that aspect it. Benefics support, malefics press, except in the upachaya houses.",
                    f"Then check the natural significators, here {', '.join(AREAS[key]['karakas'])}.",
                    "Then confirm in the divisional chart for the matter. Agreement between the two charts strengthens a reading.",
                    "Finally ask which Dasha periods are ruled by the planets involved. A natal promise is expected to show in those periods.",
                ]})

    limits = list(LIMITS)
    if key == "health":
        limits.insert(0, "This is not medical advice and no condition is being diagnosed. For any health concern, see a qualified medical professional.")
    if key == "wealth":
        limits.insert(0, "This is not financial or investment advice.")
    return {
        "topic": key, "title": label, "support_category": r["category"], "direct_answer": _direct(label, r),
        "sections": sections, "evidence": r["factors"], "rules": r["rules"], "limitations": limits,
        "suggested_followups": ["What argues against this?", "Which rules support this?", "When is this area active?", "Teach me how this is judged"],
    }


def _planet_answer(bundle: dict, name: str, depth: str, now) -> dict:
    c = bundle["analysis"]
    e = c["planets"][name]
    facts = [_planet_line(c, name) + ".",
             f"It is in {e['nakshatra']} Nakshatra, Pada {e['pada']}, whose lord is {e['nakshatra_lord']}.",
             f"Its dispositor (the lord of the sign it occupies) is {e['dispositor']}."]
    if name in PLANETS:
        owned = e["owns_houses"]
        facts.append(f"It rules the {' and '.join(_ordinal(h) for h in owned)} house{'s' if len(owned) > 1 else ''} for this Lagna ({'; '.join(HOUSE_MEANS[h] for h in owned)}).")
        facts.append(f"It aspects the {', '.join(_ordinal(h) for h in e['aspects_houses'])} house{'s' if len(e['aspects_houses']) > 1 else ''}.")
        if e["roles"]:
            facts.append(f"Its roles by lordship. {', '.join(e['roles'])}.")
    if e["conjunct"]:
        facts.append(f"It is joined by {', '.join(e['conjunct'])} in the same sign.")
    if e["aspected_by"]:
        facts.append(f"It receives the aspect of {', '.join(e['aspected_by'])}.")
    facts.append(f"In the Navamsa it is in {e['navamsa_sign']}, {e['navamsa_dignity']['status']}{', and Vargottama' if e['vargottama'] else ''}.")

    run = running(bundle["dasha"], now)
    timing = []
    if run:
        roles = [lvl for lvl in ("mahadasha", "antardasha", "pratyantardasha") if run[lvl]["lord"] == name]
        if roles:
            timing.append(f"{name} is the lord of the running {' and '.join(roles)}, so tradition treats its significations and houses as active now.")
        else:
            timing.append(f"{name} does not rule the running Mahadasha, Antardasha or Pratyantardasha.")
    for md in bundle["dasha"]["mahadashas"]:
        if md["lord"] == name:
            timing.append(f"{name} Mahadasha runs from {_date(md['start'])} to {_date(md['end'])}.")
    nxt = [u for u in upcoming(bundle["dasha"], now, 10.0) if u["antardasha"] == name and not u["is_current"]]
    if nxt:
        timing.append(f"The next {name} Antardasha runs from {_date(nxt[0]['start'])} to {_date(nxt[0]['end'])}, inside {nxt[0]['mahadasha']} Mahadasha.")

    st = e["dignity"]["strength"]
    summary = (f"{name} naturally signifies {SIGNIFIES[name]}. In this chart {_planet_line(c, name)}. "
               + ("Tradition reads this placement as strong. " if st >= 2 else "Tradition reads this placement as weakened. " if st == -3 else "")
               + (f"It carries the affairs of the {' and '.join(_ordinal(h) for h in e.get('owns_houses', []))} house into the {_ordinal(e['house'])} house." if name in PLANETS else "The nodes act through their dispositor and the planets joined to them."))
    sections = [{"title": "Chart evidence", "items": facts},
                {"title": "Why this planet matters", "items": [
                    f"A planet works through three things. What it naturally signifies ({SIGNIFIES[name]}), the houses it rules, and the house it occupies ({HOUSE_MEANS[e['house']]}).",
                    "Its dignity shows how comfortably it delivers. Its conjunctions and aspects show what modifies it."]},
                {"title": "Dasha timing", "items": timing}]
    rules = [r for r in bundle["rules"] if name in r["chart_facts"]]
    if rules:
        sections.append({"title": "Yogas involving this planet", "items": [f"{r['name']}. {r['chart_facts']} {r['traditional_result']}" for r in rules]})
    return {"topic": f"planet:{name}", "title": f"{name} in this chart", "support_category": None, "direct_answer": summary,
            "sections": sections, "evidence": [{"id": f"E{i + 1}", "polarity": "neutral", "text": t, "principle": ""} for i, t in enumerate(facts)],
            "rules": rules, "limitations": LIMITS,
            "suggested_followups": [f"What happens in {name} Dasha?", "What are my yogas?", "Tell me about my career"]}


def _areas_touched(c: dict, planet: str) -> list[str]:
    e = c["planets"][planet]
    hs = set(e.get("owns_houses", [])) | {e["house"]}
    return [a["label"] for a in AREAS.values() if hs & set(a["houses"])]


def _dasha_answer(bundle: dict, now) -> dict:
    c, d = bundle["analysis"], bundle["dasha"]
    run = running(d, now)
    if not run:
        return _fallback("The current date falls outside the 120 year Dasha cycle calculated for this chart.")
    b = d["balance_at_birth"]
    y, m, dd = b["as_years_months_days"]
    items = [f"Birth Nakshatra is {d['birth_nakshatra']}, so the cycle began in {d['starting_lord']} Mahadasha with {y} years {m} months {dd} days remaining at birth.",
             f"Mahadasha. {run['mahadasha']['lord']}, from {_date(run['mahadasha']['start'])} to {_date(run['mahadasha']['end'])}.",
             f"Antardasha. {run['antardasha']['lord']}, from {_date(run['antardasha']['start'])} to {_date(run['antardasha']['end'])}.",
             f"Pratyantardasha. {run['pratyantardasha']['lord']}, from {_date(run['pratyantardasha']['start'])} to {_date(run['pratyantardasha']['end'])}."]
    lords = []
    for lvl in ("mahadasha", "antardasha"):
        n = run[lvl]["lord"]
        lords.append(f"{n} ({lvl} lord). {_planet_line(c, n)}. Areas its houses touch. {', '.join(_areas_touched(c, n)) or 'none of the listed areas directly'}.")
    nxt = [u for u in upcoming(d, now, 5.0) if not u["is_current"]]
    return {"topic": "dasha", "title": "Current Dasha period", "support_category": None,
            "direct_answer": f"You are running {run['mahadasha']['lord']} Mahadasha, {run['antardasha']['lord']} Antardasha, {run['pratyantardasha']['lord']} Pratyantardasha. Tradition reads a period through the natal condition of its lords, summarised below.",
            "sections": [{"title": "Running periods", "items": items}, {"title": "The period lords in this chart", "items": lords},
                         {"title": "Next Antardashas", "items": [f"{u['mahadasha']} Mahadasha, {u['antardasha']} Antardasha. {_date(u['start'])} to {_date(u['end'])}." for u in nxt[:6]]},
                         {"title": "Convention", "items": [f"Vimshottari Dasha with a year of {d['year_days']} days. Dates are exact calculated boundaries, not predicted events."]}],
            "evidence": [], "rules": [], "limitations": LIMITS,
            "suggested_followups": ["What does the next five years look like?", f"Why does {run['mahadasha']['lord']} matter in my chart?", "Tell me about my career"]}


def _outlook_answer(bundle: dict, now, years: float = 5.0) -> dict:
    c, d, t = bundle["analysis"], bundle["dasha"], bundle.get("transits")
    rows = upcoming(d, now, years)
    periods = []
    for u in rows:
        n = u["antardasha"]
        tag = "Current. " if u["is_current"] else ""
        periods.append(f"{tag}{u['mahadasha']} Mahadasha, {n} Antardasha, {_date(u['start'])} to {_date(u['end'])}. {_planet_line(c, n)}. Areas its houses touch. {', '.join(_areas_touched(c, n)) or 'none of the listed areas directly'}.")
    sections = [{"title": f"Dasha periods over the next {years:g} years", "items": periods}]
    if t:
        tr = [f"{n} is transiting {t['positions'][n]['sign']}, the {_ordinal(t['positions'][n]['house_from_moon'])} from the natal Moon and the {_ordinal(t['positions'][n]['house_from_lagna'])} from the Lagna." for n in ("Saturn", "Jupiter", "Rahu")]
        ss = t["sade_sati"]
        tr.append(f"Sade Sati is {'active, ' + ss['phase'] if ss['active'] else 'not active'}. {ss['definition']}" + (" Tradition reads it as a period of pressure, responsibility and maturing. It is not a prediction of any particular event." if ss["active"] else ""))
        sections.append({"title": "Transits now", "items": tr})
        sections.append({"title": "Sign changes of the slow planets", "items": [f"{i['planet']} enters {i['enters']} on {_date(i['at'])}, the {_ordinal(i['house_from_moon'])} from the natal Moon." for i in t["ingresses"]] or ["No sign change in this window."]})
    sections.append({"title": "How to read this", "items": [
        "Dasha shows which natal planets are active. Transits show the passing background. Tradition gives the Dasha more weight.",
        "A period activates the areas listed for its lord. Whether it does so smoothly or with effort follows that planet's dignity and placement.",
        "Dates are calculated period boundaries. They are not dates of events."]})
    first = rows[0] if rows else None
    direct = (f"Over the next {years:g} years the chart passes through {len(rows)} Antardasha periods, starting with {first['mahadasha']} Mahadasha, {first['antardasha']} Antardasha. "
              "Each is listed with the areas of life its lord connects to in this chart. This is a map of traditional timing, not a forecast of events.") if first else INSUFFICIENT
    return {"topic": "outlook", "title": f"Outlook for the next {years:g} years", "support_category": None, "direct_answer": direct,
            "sections": sections, "evidence": [], "rules": [], "limitations": LIMITS,
            "suggested_followups": ["Tell me about my career", "What is my current Dasha?", "What are my yogas?"]}


def _yoga_answer(bundle: dict) -> dict:
    rs = [r for r in bundle["rules"] if r["kind"] == "yoga"]
    return {"topic": "yogas", "title": "Yogas present in this chart", "support_category": None,
            "direct_answer": (f"{len(rs)} of the {sum(1 for _ in _yoga_names())} yogas in the library have all their conditions met in this chart." if rs
                              else "None of the yogas in the library has all its conditions met in this chart."),
            "sections": [{"title": r["name"], "items": [f"Condition. {r['condition']}", f"In this chart. {r['chart_facts']}", f"Traditional reading. {r['traditional_result']}", f"Source status. {r['verification_status']}. {r['source_note']}"]} for r in rs]
            + [{"title": "Note", "items": ["A yoga is declared only when every required condition is satisfied. The library is small and does not cover every classical yoga."]}],
            "evidence": [], "rules": rs, "limitations": LIMITS, "suggested_followups": ["Tell me about my career", "What is my current Dasha?"]}


def _yoga_names():
    from .rules import RULES
    return [r for r in RULES if r.kind == "yoga"]


def _overview_answer(bundle: dict, now) -> dict:
    rows = []
    for key in AREAS:
        r = area_reading(bundle, key, now)
        rows.append(f"{r['label']}. {r['category']} ({len(r['supporting'])} supporting, {len(r['opposing'])} opposing).")
    c = bundle["analysis"]
    return {"topic": "overview", "title": "Chart overview", "support_category": None,
            "direct_answer": f"Lagna is {c['lagna']['sign']} with lord {c['lagna']['lord']}. {_planet_line(c, c['lagna']['lord'])}. The Moon is in its {c['moon']['paksha']} phase. Each life area is summarised below by the same counting rule.",
            "sections": [{"title": "Life areas", "items": rows}, {"title": "How the category is decided", "items": [CATEGORY_RULE]}],
            "evidence": [], "rules": bundle["rules"], "limitations": LIMITS,
            "suggested_followups": ["Tell me about my career", "Tell me about marriage", "What does the next five years look like?", "What are my yogas?"]}


def _fallback(reason: str = "") -> dict:
    return {"topic": "unknown", "title": "I could not match that question", "support_category": "Insufficient evidence",
            "direct_answer": (reason + " " if reason else "") + INSUFFICIENT,
            "sections": [{"title": "What I can answer", "items": [
                "A life area. Career, marriage, wealth, health, education, children, home, parents, siblings, spirituality, foreign travel, fortune, friends, obstacles.",
                "A planet. For example, why does Saturn matter in my chart.",
                "Timing. My current Dasha, or what the next five years look like.",
                "Yogas present in the chart, or an overview of all areas."]}],
            "evidence": [], "rules": [], "limitations": LIMITS,
            "suggested_followups": ["Give me an overview", "Tell me about my career", "What is my current Dasha?", "What are my yogas?"]}


def _refusal(title: str, text: str) -> dict:
    return {"topic": "declined", "title": title, "support_category": None, "direct_answer": text, "sections": [], "evidence": [], "rules": [],
            "limitations": LIMITS, "suggested_followups": ["Tell me about health and vitality", "Give me an overview"]}


def ask(bundle: dict, question: str, depth: str = "detailed", context_topic: Optional[str] = None,
        now: Optional[datetime] = None) -> dict:
    """Route a question and build an answer from chart evidence only."""
    now = now or datetime.now(timezone.utc)
    depth = depth if depth in ("simple", "detailed", "expert", "teach") else "detailed"
    q = " " + re.sub(r"[^a-z0-9 ]", " ", question.lower()) + " "

    if re.search(r" (die|death|dying|lifespan|life span|longevity|how long will i live|suicide) ", q):
        ans = _refusal("This is not something I will predict",
                       "I do not predict death or length of life. No chart factor is treated here as fixing either. If you are worried about your health, please speak with a qualified medical professional. If you are in distress, please reach out to someone you trust or a local support line.")
    elif re.search(r"lucky (number|colou?r|day|stone|gem)|gemstone|gem stone|remed|mantra|pooja|puja|numerolog|palm|tarot|compatib|match ?making|horoscope match|kundli match", q):
        ans = _fallback("This application has no verified rules for lucky numbers or colours, gemstones, remedies, mantras or chart matching.")
    else:
        planet = next((p for p in GRAHAS if f" {p.lower()} " in q), None)
        area = next((k for k, a in AREAS.items() if any(re.search(rf" {re.escape(w)}", q) for w in a["words"])), None)
        focus = "against" if re.search(r"against|contradict|weak|negative|downside|what could go wrong", q) else \
                "rules" if re.search(r"which rule|what rule|rules|source|classical|how did you|why do you say|evidence", q) else "all"
        if re.search(r"teach|learning jyotisha|as if i am learning|explain the principle", q):
            depth = "teach"
        if re.search(r"simple|simply|in short|briefly", q):
            depth = "simple"
        wants_time = re.search(r" when |timing| active ", q)
        if re.search(r"overview|summary|overall|general outlook|everything|whole chart", q) and not area:
            ans = _overview_answer(bundle, now)
        elif re.search(r"yoga", q):
            ans = _yoga_answer(bundle)
        elif re.search(r"future|next \w+ years|coming years|upcoming|outlook|forecast|years ahead|next year|transit|sade sati|20[2-9][0-9]", q) and not area:
            m = re.search(r"next (\d+|one|two|three|five|ten) years", q)
            n = {"one": 1, "two": 2, "three": 3, "five": 5, "ten": 10}.get(m.group(1), None) if m else None
            if m and n is None:
                n = int(m.group(1))
            ans = _outlook_answer(bundle, now, float(min(max(n or 5, 1), 20)))
        elif area:
            ans = _area_answer(bundle, area, depth, focus, now)
        elif planet:
            ans = _planet_answer(bundle, planet, depth, now)
        elif re.search(r"dasha|dasa|mahadasha|antardasha|period|bhukti|running", q):
            ans = _dasha_answer(bundle, now)
        elif context_topic in AREAS and (focus != "all" or wants_time or depth in ("teach", "simple") or re.search(r" why | more | explain | detail", q)):
            ans = _area_answer(bundle, context_topic, "expert" if re.search(r" more | detail", q) else depth, focus, now)
        elif context_topic and context_topic.startswith("planet:") and re.search(r" why | more | explain | when ", q):
            ans = _planet_answer(bundle, context_topic.split(":", 1)[1], depth, now)
        else:
            ans = _fallback()
        if re.search(r"guarantee|definitely|for sure|certain|will i definitely", q):
            ans["limitations"] = ["Nothing in a chart guarantees an event. Tradition speaks of tendencies and timing, and effort and circumstance remain decisive."] + ans["limitations"]

    ans["question"] = question
    ans["depth"] = depth
    ans["generated_by"] = GENERATED_BY
    return ans
