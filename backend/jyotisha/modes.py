"""Two ways of explaining one answer. Simple, for a reader new to Jyotisha. Technical, for a reader who wants the reasoning.

Both are written from the same chart facts in the bundle. Neither recalculates anything, and neither changes a classification.
The simple mode says what a placement means in a life. The technical mode says why the framework reads it that way,
with the evidence for and against. No language model is involved and nothing is cached.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from . import guide, reading as R
from . import taxonomy as T
from .consult import AREAS, HOUSE_MEANS, LIMITS, SIGNIFIES, _area_answer, _dasha_answer, _date, _ordinal
from .dasha import running, upcoming
from .zodiac import RASHIS

VERSION = "1"                         # raise when the wording rules of either mode change
MODES = {"simple": "Simple explanation", "technical": "Technical interpretation"}
PLANETS7 = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
ENGLISH = {r[0]: r[1] for r in RASHIS}
KENDRA, TRIKONA, DUSTHANA = (1, 4, 7, 10), (5, 9), (6, 8, 12)
FACT, READING, LIMIT = "Chart fact", "Traditional reading", "Limits"


def supports(topic: Optional[str]) -> bool:
    """Whether this topic has two real modes. Others keep their one answer rather than getting padded text."""
    if not topic:
        return False
    return topic in AREAS or topic in ("dasha", "yogas") or (topic.startswith("planet:") and topic.split(":", 1)[1] in SIGNIFIES)


def _s(n: int) -> str:
    return "" if n == 1 else "s"


def _list(names) -> str:
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _houses(hs) -> str:
    return _list(_ordinal(h) for h in hs)


def _place(c: dict, p: str) -> str:
    e = c["planets"][p]
    return f"{p} in {e['sign']} in the {_ordinal(e['house'])} house"


def _in(status: str) -> str:
    return {"exalted": "exalted", "moolatrikona": "in its Moolatrikona sign", "own sign": "in its own sign", "friend's sign": "in a friend's sign",
            "neutral sign": "in a neutral sign", "enemy's sign": "in an enemy's sign", "debilitated": "debilitated", "not assigned": "with no dignity assigned"}.get(status, status)


def _strength_plain(e: dict) -> str:
    st = e["dignity"]["status"]
    return {"exalted": "This is the sign where it is considered at its best, so its themes come through clearly.",
            "moolatrikona": "This is a sign of special strength for it, so its themes come through clearly.",
            "own sign": "This is a sign it rules, so it is on home ground and works steadily.",
            "friend's sign": "It is a guest in a friendly sign, which is a comfortable position.",
            "neutral sign": "The sign is neither friendly nor unfriendly to it, so its strength is average.",
            "enemy's sign": "The sign belongs to a planet it does not get along with, so it works with some friction.",
            "debilitated": "This is the sign where it is considered least comfortable, so its themes can take more effort to bring out.",
            "not assigned": ""}[st]


def _periods(bundle: dict, name: str, now: datetime):
    run = running(bundle["dasha"], now)
    roles = [lvl for lvl in ("mahadasha", "antardasha", "pratyantardasha") if run and run[lvl]["lord"] == name]
    own = [md for md in bundle["dasha"]["mahadashas"] if md["lord"] == name and md["end"] > bundle["dasha"]["birth"]]
    nxt = [u for u in upcoming(bundle["dasha"], now, 10.0) if u["antardasha"] == name and not u["is_current"]]
    return run, roles, own, nxt


# ---------- planets ----------

def _planet_simple(bundle: dict, name: str, now: datetime) -> dict:
    c = bundle["analysis"]
    e = c["planets"][name]
    node = name not in PLANETS7
    run, roles, own, nxt = _periods(bundle, name, now)
    house = R.HOUSE_PLAIN[e["house"]]
    blocks = []

    meaning = [f"In Jyotisha each planet is linked with certain parts of life. {name} is linked with {R.STANDS_FOR[name]}."]
    if node:
        meaning.append(f"{name} is not a physical planet. It is one of the two points where the Moon's path crosses the Sun's path, and Jyotisha treats it as a shadow planet that works through the planets around it.")
    blocks.append({"heading": "What this placement means", "points": meaning})

    here = [f"At your birth {name} was in the sign {e['sign']} ({ENGLISH[e['sign']]}). Counting signs from your rising sign, that is your {_ordinal(e['house'])} house. "
            f"A house is one of twelve areas of life, and the {_ordinal(e['house'])} is about {house}."]
    if _strength_plain(e):
        here.append(_strength_plain(e))
    if e.get("combust", {}).get("is_combust"):
        here.append(f"{name} was also close to the Sun in the sky. Jyotisha calls this combustion and reads it as the Sun outshining the planet, which tempers its results.")
    if e.get("retrograde"):
        here.append(f"{name} appeared to move backwards at the time. This is called retrograde motion, and it is often read as the planet working in a more inward or unconventional way.")
    if e["conjunct"]:
        here.append(f"It shares the sign with {_list(e['conjunct'])}, so what {'they stand' if len(e['conjunct']) > 1 else 'it stands'} for blends with {name}'s themes: "
                    + "; ".join(f"{p} with {R.STANDS_FOR[p]}" for p in e["conjunct"]) + ".")
    blocks.append({"heading": "How it appears in your chart", "points": here})

    theme = R.STANDS_FOR[name].split(",")[0].split(" and ")[0]
    why = [f"The simplest reading is that {name}'s themes, {theme} above all, show up most in the part of life to do with {house}. That is where {name} is most likely to be noticed."]
    if node:
        d = c["planets"][e["dispositor"]]
        why.append(f"Because {name} borrows its character from the owner of its sign, look at {e['dispositor']}, which sits in your {_ordinal(d['house'])} house of {R.HOUSE_PLAIN[d['house']]}. "
                   f"How {e['dispositor']} is doing colours how {name} behaves.")
    else:
        why.append(f"{name} also looks after {R.houses_plain(e['owns_houses'])} in your chart, because it owns the sign{_s(len(e['owns_houses']))} there. "
                   f"So those matters tend to follow {name} into the area of {house}.")
        label = e["functional"]["label"]
        why.append({"favourable": f"For your rising sign {name} is counted among the helpful planets.",
                    "challenging": f"For your rising sign {name} is counted among the planets that ask more of you.",
                    "mildly challenging": f"For your rising sign {name} leans towards asking for effort more than handing out ease.",
                    "mixed": f"For your rising sign {name} carries both helpful and demanding duties.",
                    "neutral": f"For your rising sign {name} is neither especially helpful nor especially demanding."}.get(label, ""))
    blocks.append({"heading": "Why it may matter in everyday life", "points": [w for w in why if w]})

    when = ["Jyotisha divides life into planetary periods called Dashas. A planet's themes are felt most during its own periods."]
    if roles and roles != ["pratyantardasha"]:
        when.append(f"You are in a {name} period right now, so this placement is in the foreground at present.")
    elif roles:
        when.append(f"A short {name} sub period is running right now, which brings this placement forward for some months.")
    for md in own[:1]:
        when.append(f"The long {name} period (Mahadasha) runs from {R.day(md['start'])} to {R.day(md['end'])}, roughly from age {R.age_at(bundle, md['start']):g} to {R.age_at(bundle, md['end']):g}.")
    if nxt:
        when.append(f"A shorter {name} sub period (Antardasha) comes next from {R.day(nxt[0]['start'])} to {R.day(nxt[0]['end'])}.")
    if not roles and not own and not nxt:
        when.append(f"No {name} period falls in the years calculated ahead, so it stays in the background.")
    blocks.append({"heading": "When it becomes particularly relevant", "points": when})

    limits = ["One placement is one voice in the chart. It shows a theme and where to look for it. It does not decide an outcome by itself."]
    if node:
        limits.append(f"Schools of Jyotisha differ on how to rate the strength of {name}, so no strength rating is given here.")
    limits.append("A period shows emphasis. It is not a date for an event.")
    blocks.append({"heading": "Important qualifications", "points": limits})

    lead = (f"In plain terms, {name} in your {_ordinal(e['house'])} house links {R.STANDS_FOR[name]} with {house}.")
    return {"title": f"{name} in your chart", "direct_answer": lead, "plain_answer": blocks}


def _planet_technical(bundle: dict, name: str, now: datetime) -> dict:
    c = bundle["analysis"]
    e = c["planets"][name]
    node = name not in PLANETS7
    conv = c.get("conventions", {})
    cfg = bundle["record"].get("config", {})
    run, roles, own, nxt = _periods(bundle, name, now)
    lagna = c["lagna"]["sign"]
    disp = e["dispositor"]
    de = c["planets"][disp]
    blocks = []

    # 1. Placement
    p1 = [f"{name} is at {e['degrees_dms']} of {e['sign']}, the {_ordinal(e['house'])} house by whole sign from {lagna} Lagna."]
    if e.get("retrograde"):
        p1.append(f"It is retrograde (vakri).")
    cb = e.get("combust") or {}
    if cb.get("is_combust"):
        p1.append(f"It is combust (asta), {cb['separation']:.1f}° from the Sun against an orb of {cb['orb']}°.")
    p1.append(f"By nature it is a {e['nature']} (naisargika). " + (f"It has no fixed functional role for {lagna} Lagna. " if node else f"Its functional role for {lagna} Lagna is {e['functional']['label']}. ") + e["functional"]["reason"])
    blocks.append({"heading": "Placement and chart context", "kind": FACT, "points": p1})

    # 2. House and house lord
    p2 = [f"The {_ordinal(e['house'])} house (bhava) signifies {HOUSE_MEANS[e['house']]}. Its lord is {disp}, placed as {_place(c, disp)}, {_in(de['dignity']['status'])}."]
    kind_h = "a kendra" if e["house"] in KENDRA else "a trikona" if e["house"] in TRIKONA else "a dusthana" if e["house"] in DUSTHANA else "an upachaya" if e["house"] in (3, 11) else "a neutral house"
    p2.append(f"The {_ordinal(e['house'])} is {kind_h}.")
    if not node:
        for h in e["owns_houses"]:
            hs = c["houses"][str(h)]
            occ = f"occupied by {_list(hs['occupants'])}" if hs["occupants"] else "unoccupied"
            asp = f"aspected by {_list(hs['aspected_by'])}" if hs["aspected_by"] else "unaspected"
            away = (h - e["house"]) % 12
            p2.append(f"It rules the {_ordinal(h)} house ({HOUSE_MEANS[h]}), {hs['sign']}, {occ} and {asp}. "
                      + ("It sits in that house itself." if away == 0 else f"From that house it stands in the {_ordinal((e['house'] - h) % 12 + 1)}."))
        if e.get("roles"):
            p2.append(f"Roles by lordship: {', '.join(e['roles'])}.")
    else:
        p2.append(f"{name} is assigned no lordship here. {conv.get('nodes', '')}".strip())
    blocks.append({"heading": "House and house lord analysis", "kind": FACT, "points": p2})

    # 3. Sign, dispositor, dignity
    p3 = [f"Dignity: {e['dignity']['status']}. {e['dignity']['detail']}"]
    p3.append(f"Dispositor: {disp}. {de['dignity']['detail']} It is {de['functional']['label']} for this Lagna"
              + (", and combust" if (de.get("combust") or {}).get("is_combust") else "") + (", and retrograde" if de.get("retrograde") else "") + ".")
    if disp == name:
        p3[-1] = f"{name} is in its own sign, so it is its own dispositor."
    if conv.get("dignity"):
        p3.append(f"Convention applied. {conv['dignity']}")
    blocks.append({"heading": "Sign, dispositor and dignity", "kind": FACT, "points": p3})

    # 4. Nakshatra
    nl = e["nakshatra_lord"]
    ne = c["planets"][nl]
    p4 = [f"{e['nakshatra']}, Pada {e['pada']}. The Nakshatra lord is {nl}" + (", which is the planet itself." if nl == name else f", placed as {_place(c, nl)}, {_in(ne['dignity']['status'])}.")]
    links = [x for x in (("its dispositor", disp), ("its Nakshatra lord", nl)) if run and x[1] in (run["mahadasha"]["lord"], run["antardasha"]["lord"]) and x[1] != name]
    blocks.append({"heading": "Nakshatra and its lord", "kind": FACT, "points": p4})

    # 5. Conjunctions and aspects
    p5 = []
    for p in e["conjunct"]:
        pe = c["planets"][p]
        p5.append(f"Conjunct {p} ({pe['nature']} by nature, {pe['functional']['label']} for this Lagna) at {pe['degrees_dms']}, {abs(pe['degrees_in_sign'] - e['degrees_in_sign']):.1f}° apart.")
    for p in e["aspected_by"]:
        pe = c["planets"][p]
        p5.append(f"Aspected by {p} ({pe['nature']} by nature) from the {_ordinal(pe['house'])} house.")
    if not node and e.get("aspects_houses"):
        p5.append(f"It aspects the {_houses(e['aspects_houses'])} house{_s(len(e['aspects_houses']))}: "
                  + "; ".join(f"{_ordinal(h)} ({c['houses'][str(h)]['sign']}, lord {c['houses'][str(h)]['lord']})" for h in e["aspects_houses"]) + ".")
    for x in c.get("exchanges", []):
        if name in x["planets"]:
            other = [p for p in x["planets"] if p != name][0]
            p5.append(f"Exchange of signs (parivartana) with {other}, linking the {_houses(x['houses'])} houses.")
    if not e["conjunct"] and not e["aspected_by"]:
        p5.append("No planet is conjunct it and none aspects it under the aspect rule applied.")
    if conv.get("aspects"):
        p5.append(f"Convention applied. {conv['aspects']}")
    blocks.append({"heading": "Conjunctions and applicable aspects", "kind": FACT, "points": p5})

    # 6. Divisional charts. Navamsa always. Others only where this planet owns or occupies the house that chart is read for.
    p6 = [f"Navamsa (D9): {e['navamsa_sign']}, {_in(e['navamsa_dignity']['status'])}" + (". Vargottama, the same sign in D1 and D9." if e["vargottama"] else ".")]
    touched = set(e.get("owns_houses", [])) | {e["house"]}
    for n, h in ((10, 10), (7, 5), (4, 4), (2, 2), (12, 9), (3, 3)):
        v = bundle["vargas"].get(str(n))
        if v and h in touched and name in v["placements"]:
            sign = RASHIS[v["placements"][name] - 1][0]
            p6.append(f"{v['name']} (D{n}), read for {v['area'].lower()}: {sign}, the {_ordinal((v['placements'][name] - v['placements']['Lagna']) % 12 + 1)} from the D{n} Lagna. "
                      f"Included because {name} {'occupies' if e['house'] == h else 'rules'} the {_ordinal(h)} house.")
    p6.append("Divisional positions shift with small changes in birth time. Treat them as supporting evidence only when the time is reliable.")
    blocks.append({"heading": "Relevant divisional chart evidence", "kind": FACT, "points": p6})

    # 7. Dasha
    p7 = []
    if run:
        p7.append(f"Running periods: {run['mahadasha']['lord']} Mahadasha to {_date(run['mahadasha']['end'])}, {run['antardasha']['lord']} Antardasha to {_date(run['antardasha']['end'])}, "
                  f"{run['pratyantardasha']['lord']} Pratyantardasha to {_date(run['pratyantardasha']['end'])}.")
        p7.append(f"{name} is the {_list(r.capitalize() for r in roles)} lord now." if roles else f"{name} holds none of the three running levels.")
        for what, who in links:
            p7.append(f"{who}, {what}, is a running period lord, so {name} is activated indirectly through it.")
        joined = [p for p in e["conjunct"] if p in (run["mahadasha"]["lord"], run["antardasha"]["lord"])]
        if joined:
            p7.append(f"It is conjunct the running period lord {_list(joined)}, which also brings it into play.")
    for md in own:
        p7.append(f"{name} Mahadasha: {_date(md['start'])} to {_date(md['end'])}.")
    if nxt:
        p7.append(f"Next {name} Antardasha: {_date(nxt[0]['start'])} to {_date(nxt[0]['end'])}, in {nxt[0]['mahadasha']} Mahadasha.")
    p7.append(f"Vimshottari from the Moon's Nakshatra, year of {cfg.get('dasha_year_days', 365.25)} days.")
    blocks.append({"heading": "Dasha activation and timing", "kind": FACT, "points": p7})

    # 8. Supporting and conflicting factors. Each is a stated fact with the principle that makes it count.
    ben, mal = set(c["benefics"]), set(c["malefics"])
    sup, con = [], []
    st = e["dignity"]["strength"]
    if st >= 1:
        sup.append(f"Dignity is {e['dignity']['status']}. A planet in a sign of strength or friendship is read as able to deliver.")
    if st < 0:
        con.append(f"Dignity is {e['dignity']['status']}. A planet in an unfriendly sign or in debilitation is read as hampered.")
    if e["vargottama"]:
        sup.append("Vargottama. The same sign in D1 and D9 is read as steadiness.")
    if e["navamsa_dignity"]["strength"] >= 1:
        sup.append(f"Navamsa dignity is {e['navamsa_dignity']['status']}, which backs the D1 placement.")
    if e["navamsa_dignity"]["strength"] < 0:
        con.append(f"Navamsa dignity is {e['navamsa_dignity']['status']}, which qualifies the D1 placement.")
    if cb.get("is_combust"):
        con.append("Combust. Nearness to the Sun is read as reducing a planet's independent strength.")
    if e["house"] in KENDRA + TRIKONA:
        sup.append(f"Placed in {kind_h}. Kendras and trikonas are the houses where planets act most constructively.")
    if e["house"] in DUSTHANA:
        con.append(f"Placed in a dusthana. The 6th, 8th and 12th are read as houses of strain, though malefics there can serve a purpose.")
    lab = e["functional"]["label"]
    if lab == "favourable":
        sup.append(f"Functional benefic for {lagna} Lagna. {e['functional']['reason']}")
    if "challenging" in lab:
        con.append(f"Functional role is {lab}. {e['functional']['reason']}")
    for p in e["conjunct"] + e["aspected_by"]:
        how = "conjunction" if p in e["conjunct"] else "aspect"
        if p in ben:
            sup.append(f"{how.capitalize()} of the natural benefic {p}.")
        elif p in mal and p != name:
            con.append(f"{how.capitalize()} of the natural malefic {p}.")
    if disp != name:
        if de["dignity"]["strength"] >= 1:
            sup.append(f"Dispositor {disp} is {_in(de['dignity']['status'])}. A strong dispositor supports the planets in its sign.")
        if de["dignity"]["strength"] < 0 or (de.get("combust") or {}).get("is_combust"):
            con.append(f"Dispositor {disp} is {_in(de['dignity']['status'])}" + (" and combust" if (de.get("combust") or {}).get("is_combust") else "") + ". A weak dispositor limits the planets in its sign.")
    p8 = [f"Supporting. {s}" for s in sup] + [f"Conflicting. {s}" for s in con]
    if e.get("retrograde"):
        p8.append("Qualification. Retrograde. Schools differ on whether retrogression strengthens or complicates a planet, so it is noted and not scored.")
    if p8:
        blocks.append({"heading": "Supporting and conflicting factors", "kind": READING, "points": p8})

    # 9. Synthesis. Yogas only as audited, condition by condition.
    audit = [y for y in guide.yoga_audit(bundle) if name in y.get("planets", [])]
    held = [y for y in audit if y["status"].startswith(("Established", "Partially"))]
    p9 = []
    if sup or con:
        p9.append(f"{len(sup)} supporting and {len(con)} conflicting consideration{_s(len(con))} are listed above. They are not weighted, and a count does not settle an outcome.")
    p9.append(f"{name} naturally signifies {SIGNIFIES[name]}. Read with the above, those significations are expected to work through the {_ordinal(e['house'])} house"
              + (f" and the {_houses(e['owns_houses'])} house{_s(len(e['owns_houses']))} it rules." if not node else f" and through {disp} and any planets conjunct it."))
    for y in held:
        p9.append(f"{y['name']}: {y['status']}. Deciding condition. {y['deciding']}." + (f" {y['disputed']}" if y.get("disputed") else ""))
    rest = [y["name"] for y in audit if y not in held and y["status"] == "Not established"]
    if rest:
        p9.append(f"Checked and not established for this planet: {_list(sorted(set(rest)))}.")
    if node:
        p9.append(f"Schools differ on dignity, lordship and aspects for the nodes, so none is assigned. The {cfg.get('node_type', 'mean')} node is used. The true node can differ by over a degree.")
    p9.append("The principles applied are commonly taught Parashari rules. No classical verse is quoted, because none has yet been verified for this application.")
    blocks.append({"heading": "Technical synthesis and limitations", "kind": LIMIT, "points": p9})

    lead = (f"{name} at {e['degrees_dms']} {e['sign']} in the {_ordinal(e['house'])} bhava, {e['nakshatra']} Pada {e['pada']}, dispositor {disp}. "
            f"The sections below set out why the framework reads it as it does, and what supports or qualifies that reading.")
    return {"title": f"{name} in your chart", "direct_answer": lead, "plain_answer": blocks}


# ---------- life areas ----------

def _area_modes(bundle: dict, key: str, mode: str, now: datetime) -> dict:
    full = _area_answer(bundle, key, "expert", "all", now, "")
    label = AREAS[key]["label"]
    shown = {p for b in full.get("plain_answer", []) for p in b["points"]}            # what the main answer already says, word for word
    if mode == "technical":
        blocks = [{"heading": s["title"], "kind": FACT if s["title"].startswith(("Chart evidence", "Dasha timing", "Relevant divisional")) else LIMIT if s["title"].startswith("How the category") else READING,
                   "points": [i for i in s["items"] if i not in shown]} for s in full["sections"]]
        return {"title": full["title"], "rating": full.get("rating"), "direct_answer": f"The technical basis for the reading of {label.lower()}: the factors for and against with the principle behind each, divisional evidence and how the label is decided. The house, planet and period tables are in the main answer.",
                "plain_answer": [b for b in blocks if b["points"]]}      # the house, planet and period tables stay in the main answer and are not shown twice
    sm = guide.area_simple(bundle, key, AREAS, full.get("rating") or "Insufficient evidence for a firm assessment")
    blocks = [{"heading": "What this area covers", "points": [sm["what"]]},
              {"heading": "How it appears in your chart", "points": [p for p in list(sm.get("in_chart") or []) + [sm.get("why_houses")] if p]},
              {"heading": "Why it may matter in everyday life", "points": [full["main"]["overall"], full["main"]["everyday"][0]]}]
    when = ["Jyotisha divides life into planetary periods called Dashas. An area comes forward when a planet tied to it rules the period."]
    wins = full.get("windows") or []
    cur = [w for w in wins if w.get("status") == "now"]
    ahead = [w for w in wins if w.get("status") not in ("now", "past")]
    if cur:
        when.append(f"Such a period is running now. It lasts until {R.day(cur[0]['end'])}.")
    if ahead:
        when.append(f"The next one runs from {R.day(ahead[0]['start'])} to {R.day(ahead[0]['end'])}, around age {ahead[0]['age_from']} to {ahead[0]['age_to']}.")
    if not cur and not ahead:
        when.append("No period closely tied to this area falls in the years calculated ahead.")
    blocks.append({"heading": "When it becomes particularly relevant", "points": when})
    blocks.append({"heading": "Important qualifications", "points": ["This is a reading of themes and emphasis. It does not say that any event has happened or will happen.",
                                                                    "The label on this area sums up how the main factors stand together. It is a guide to the balance of evidence and not a score."]})
    return {"title": full["title"], "rating": full.get("rating"), "direct_answer": sm.get("definition") or sm["what"], "plain_answer": [b for b in blocks if b["points"]]}


# ---------- dasha ----------

def _dasha_modes(bundle: dict, mode: str, now: datetime) -> dict:
    full = _dasha_answer(bundle, now)
    if mode == "technical":
        return {"title": full["title"], "direct_answer": "The running periods, the condition of each period lord in this chart, the next sub periods and the convention used to calculate them.",
                "plain_answer": [{"heading": s["title"], "kind": LIMIT if s["title"] == "Convention" else FACT, "points": s["items"]} for s in full["sections"] if s["items"]],
                "tables": full.get("tables", [])}
    cards = guide.dasha_simple(bundle)["cards"]
    return {"title": full["title"], "direct_answer": "A Dasha is a planetary period. Here is what the one you are in means, in everyday words.",
            "plain_answer": [{"heading": x["heading"], "points": [x["text"]]} for x in cards]}


def _yoga_modes(bundle: dict, mode: str, now: datetime) -> dict:
    """The same yoga conclusions as the main answer. Simple gives the meaning and the verdict. Technical gives the rule, each condition and what was noted."""
    from . import interpret
    y = interpret.build(bundle, now)["yogas"]
    est = y["established"]
    if mode == "technical":
        blocks = [{"heading": f"{e['name']}. {e['status']}", "kind": FACT,
                   "points": ["Rule. " + e["reasoning"]["rule"]] + e["reasoning"]["conditions"]
                             + (["Role for this Lagna. " + ". ".join(e["reasoning"]["roles"]) + "."] if e["reasoning"]["roles"] else [])
                             + (["Noted. " + ". ".join(e["reasoning"]["noted"]) + "."] if e["reasoning"]["noted"] else [])
                             + (["Where authorities differ. " + e["reasoning"]["disputed"]] if e["reasoning"]["disputed"] else [])} for e in est]
        if y["partial"]:
            blocks.append({"heading": "Partly formed", "kind": LIMIT, "points": [f"{x['name']}. {x['text']}" for x in y["partial"]]})
        if y["not_evaluated"]:
            blocks.append({"heading": "Not evaluated", "kind": LIMIT, "points": [f"{x['name']}. {x['text']}" for x in y["not_evaluated"]]})
        return {"title": "Yogas in your chart, the technical basis", "direct_answer": "The rule for each established yoga as applied here, with every condition as it stands in your chart.",
                "plain_answer": blocks or [{"heading": "None established", "kind": FACT, "points": y["synthesis"]}]}
    blocks = [{"heading": "What a yoga is", "points": ["A yoga is a named pattern of planets. It adds a theme to a chart. How much it gives depends on the condition of the planets that form it."]}]
    for e in est:
        blocks.append({"heading": e["name"], "points": [e["traditional"], e["conclusion"].split(" Note that")[0]]})
    blocks.append({"heading": "The overall picture", "points": [y["synthesis"][0], y["synthesis"][-1]] if len(y["synthesis"]) > 1 else y["synthesis"]})
    return {"title": "Yogas in your chart, simply", "direct_answer": (f"Your chart has {len(est)} established yoga{_s(len(est))}. {est[0]['name']} matters most." if est else y["synthesis"][0]), "plain_answer": blocks}


def explain(bundle: dict, topic: str, mode: str, now: Optional[datetime] = None) -> dict:
    """One answer for one topic in one mode. Raises ValueError for a topic or mode that has no such answer."""
    now = now or datetime.now(timezone.utc)
    topic = T.resolve(topic) or topic
    if mode not in MODES or not supports(topic):
        raise ValueError("no such mode for this topic")
    if topic.startswith("planet:"):
        name = topic.split(":", 1)[1]
        out = _planet_simple(bundle, name, now) if mode == "simple" else _planet_technical(bundle, name, now)
    elif topic == "dasha":
        out = _dasha_modes(bundle, mode, now)
    elif topic == "yogas":
        out = _yoga_modes(bundle, mode, now)
    else:
        out = _area_modes(bundle, topic, mode, now)
    out.update({"topic": topic, "mode": mode, "mode_label": MODES[mode], "mode_version": VERSION,
                "limitations": LIMITS, "generated_by": "Worked out by fixed rules from your chart. No birth data left this server."})
    return out
