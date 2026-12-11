"""The one interpretation of a chart. Every page, every answer and every report reads from this object.

Nothing here calculates astronomy and nothing here is written by a language model. The engine takes the verified chart
(positions, houses, lordships, dignity, aspects, divisional charts, yogas as audited, Dasha periods) and explains what
it means for this person. The same chart always gives the same interpretation, and each feature shows a part of it.

    overview   a short synthesis of the whole horoscope
    areas      the life areas, each in six parts
    yogas      every established yoga explained for this chart, the partly met ones, and how they stand together
    periods    what the running Mahadasha and Antardasha bring forward

Provenance (which rule gave which statement) is kept with each reading and is not repeated in the wording.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from . import guide, personal, reading as R, synthesis
from .consult import AREAS, GENERAL_NOTE, PARTNER_BY_PLANET, RATING, SIGN_TRAITS, WORK_BY_PLANET, _date, _why_relevant, area_main, area_reading, meaning
from .dasha import running, upcoming
from .synthesis import FOCUS, GOOD, HARD, NOUN, _join, _n, _o
from .zodiac import RASHIS

VERSION = "8"                     # interpretation version. Shown in reports, so a reading can be tied to the rules that produced it
PLANETS7 = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
ENGLISH = {r[0]: r[1] for r in RASHIS}
ORDER = ["Strong traditional support", "Moderate traditional support", "Mixed indications", "Limited traditional support"]

# How a matter tends to unfold, by the house its ruling planet occupies.
WAY = {1: "through your own initiative and the way you present yourself", 2: "through family, speech and what you build up materially",
       3: "through steady personal effort, communication and short journeys", 4: "close to home, through property, comfort and your roots",
       5: "through learning, creativity and the people you guide or raise", 6: "through service, daily routine and working through competition or difficulty",
       7: "through partnership, clients and dealings with other people", 8: "through change, research and periods that reshape your plans",
       9: "through teachers, belief, long journeys and good fortune", 10: "in public view, through work, responsibility and reputation",
       11: "through friends, networks and long held aims", 12: "away from familiar ground, through distant places, retreat or work behind the scenes"}
# The manner a planet brings to whatever it governs.
STYLE = {"Sun": "taking the lead and standing by your word", "Moon": "responding to people and circumstances with feeling and adaptability",
         "Mars": "acting decisively and meeting things head on", "Mercury": "thinking it through, comparing options and talking it over",
         "Jupiter": "taking the long view and leaning on principle and good counsel", "Venus": "seeking agreement, ease and what is pleasing",
         "Saturn": "patient, methodical work that builds slowly", "Rahu": "ambition and an unconventional route", "Ketu": "detachment and an inward focus"}
# What a demanding planet tends to ask for in everyday terms, and what a helpful one tends to give.
ASKS = {"Saturn": "progress tends to come in steps, with responsibility arriving before reward", "Mars": "there can be bursts of urgency or friction, so pacing yourself helps",
        "Sun": "pride or questions of authority can enter, so it helps to share the credit", "Rahu": "restlessness or sudden turns are possible, so it helps to check a bold move twice",
        "Ketu": "interest can come and go, so it helps to keep a steady routine", "Moon": "feelings can run high and change, so it helps not to decide in the moment",
        "Mercury": "attention can scatter, so it helps to finish one thing at a time"}
GIVES = {"Jupiter": "advice from a mentor or elder is worth seeking here, and goodwill tends to be returned", "Venus": "cooperation and a pleasant manner smooth the way",
         "Mercury": "clear thinking and good conversation open doors", "Moon": "care from others, and your own sensitivity, are an asset here"}
KIND_RANK = {"YOGA_RAJA": 0, "YOGA_DHANA": 0, "YOGA_RUCHAKA": 1, "YOGA_BHADRA": 1, "YOGA_HAMSA": 1, "YOGA_MALAVYA": 1, "YOGA_SHASHA": 1, "YOGA_GAJAKESARI": 1,
             "YOGA_BUDHADITYA": 2, "YOGA_CHANDRA_MANGALA": 2, "YOGA_VIPARITA_RAJA": 2, "YOGA_PARIVARTANA": 2, "LAGNA_LORD_STRONG": 2, "LAGNA_LORD_WEAK": 2, "FACT_VARGOTTAMA": 3}
VIPARITA = {"Harsha": ("6th", "the capacity to outlast opposition, illness or debt"), "Sarala": ("8th", "steadiness through crises and sudden change"),
            "Vimala": ("12th", "independence, thrift and ease with solitude or distance")}
THEME = {"YOGA_RAJA": "standing, responsibility and recognition", "YOGA_DHANA": "earning and building wealth", "YOGA_GAJAKESARI": "judgment, reputation and goodwill",
         "YOGA_BUDHADITYA": "intellect, speech and skill with ideas", "YOGA_CHANDRA_MANGALA": "enterprise and the drive to earn", "YOGA_RUCHAKA": "courage, energy and command",
         "YOGA_BHADRA": "intelligence, learning and communication", "YOGA_HAMSA": "wisdom, character and respect", "YOGA_MALAVYA": "comfort, charm and harmonious relationships",
         "YOGA_SHASHA": "authority, discipline and staying power", "YOGA_VIPARITA_RAJA": "gain that comes through or after difficulty", "YOGA_PARIVARTANA": "a close tie between two parts of life",
         "FACT_VARGOTTAMA": "added steadiness", "LAGNA_LORD_STRONG": "vitality and self direction", "LAGNA_LORD_WEAK": "a need to look after energy and direction"}


# What each combination means for the person, before any mechanics. The second sentence depends on how well the planets involved are placed.
SIGNIF = {"YOGA_RAJA": "You are likely to be given responsibility, and to be recognised for it, beyond what your starting point alone would predict.",
          "YOGA_DHANA": "You have a real capacity to build wealth over time, both by earning and by holding on to what you earn.",
          "YOGA_GAJAKESARI": "People tend to trust your judgment and think well of you, and that reputation opens doors.",
          "YOGA_BUDHADITYA": "You have a sharp, articulate mind, and are at your best explaining, analysing or negotiating.",
          "YOGA_CHANDRA_MANGALA": "You have a strong drive to earn and to make things happen, and you do not sit still for long.",
          "YOGA_RUCHAKA": "You have unusual courage and competitive energy, and you take command naturally.",
          "YOGA_BHADRA": "You have an unusually capable mind for learning, speaking and trade, and people notice it.",
          "YOGA_HAMSA": "You carry a natural sense of fairness and good sense, and people tend to respect you for it.",
          "YOGA_MALAVYA": "You have charm, taste and a gift for harmony, and life tends to give you access to good things.",
          "YOGA_SHASHA": "You have unusual staying power and a head for organisation, and tend to rise through persistence.",
          "YOGA_VIPARITA_RAJA": "Setbacks have a way of turning to your advantage. You tend to come through difficulty better placed than before.",
          "YOGA_PARIVARTANA": "Two parts of your life are bound together, so that progress in one reliably moves the other.",
          "FACT_VARGOTTAMA": "A part of your nature is unusually consistent, the same on the surface as underneath.",
          "LAGNA_LORD_STRONG": "You have good vitality and a clear sense of your own direction.", "LAGNA_LORD_WEAK": "Your energy and direction need more looking after than most people's."}
EXPRESSION = {"prominent": "In your chart this is well supported, so expect it to be a visible part of your life.",
              "moderate": "In your chart this is real but conditional. It tends to show in certain periods, or after sustained effort, and less on its own.",
              "limited": "In your chart the planets involved are under strain, so treat this as a quiet tendency and do not count on it."}


def _cap(s: str) -> str:
    return s[0].upper() + s[1:] if s else s


def _hp(hs) -> str:
    return R.houses_plain(list(hs)) if hs else ""


# ---------------------------------------------------------------- yogas

def _planet_state(c: dict, p: str) -> dict:
    k = synthesis.condition(c, p)
    e = c["planets"][p]
    k.update({"owns": list(e.get("owns_houses", [])), "functional": e["functional"]["label"], "nav": e["navamsa_dignity"]["strength"] if p in PLANETS7 else 0,
              "vargottama": e["vargottama"], "conjunct": e["conjunct"]})
    return k


def _tier(states: list[dict], modifiers: list[str]) -> str:
    v = [s["verdict"] for s in states]
    if any(x == "weak" for x in v) or (v and all(x == "qualified" for x in v)):
        return "weakened"
    if all(x in ("firm", "moderate") for x in v) and any(x == "firm" for x in v) and not modifiers:
        return "well supported"
    return "qualified"


TIER_WORDS = {"well supported": "Well supported", "qualified": "Established, with qualifications", "weakened": "Established, but weakened"}


def _limits(c: dict, states: list[dict], modifiers: list[str], theme: str) -> tuple[list[str], list[str]]:
    """What strengthens the combination and what limits it, each said in terms of what it changes."""
    up, down = [], []
    for s in states:
        p = s["planet"]
        P = _n(p, True)
        if s["verdict"] == "firm":
            up.append(f"{P} is in good condition, so its share of the combination can come through plainly.")
        if s["strength"] >= 2:
            up.append(f"{P} is strong by sign in {s['sign']}, which gives the combination real capacity and not only its form.")
        if s["vargottama"]:
            up.append(f"{P} holds the same sign in the Navamsa, which adds steadiness to what it promises.")
        elif s["nav"] >= 2:
            up.append(f"{P} is strong in the Navamsa, the chart used to test a planet's deeper strength, so its promise is more likely to hold over time.")
        if s["combust"]:
            down.append(f"{P} is close to the Sun (combust). Its contribution tends to be less visible, or to be credited to someone in authority, so {theme} may arrive more quietly than the name of the yoga suggests.")
        if s["debilitated"]:
            down.append(f"{P} is in its weakest sign. That side of the combination needs time and deliberate effort to develop. Whether the weakness is cancelled is a separate question this reading does not settle.")
        elif s["strength"] < 0:
            down.append(f"{P} is in an unfriendly sign, so it works with some friction.")
        if s["place"] == "difficult":
            down.append(f"{P} sits in the {_o(s['house'])} house, a demanding position, so results tend to come through or after a testing stretch connected with {R.HOUSE_PLAIN[s['house']]}.")
        if s["nav"] == -3 and not s["debilitated"]:
            down.append(f"{P} is weak in the Navamsa, so the result may be less than it first appears.")
        hard = [h for h in s["owns"] if h in (6, 8, 12)]
        if hard and s["place"] != "difficult" and any(p in m and "lord of house" in m for m in modifiers):
            down.append(f"{P} also rules the {_join(_o(h) for h in hard)} house, so some of the strain of {_hp(hard)} travels with whatever it gives.")
    for m in modifiers:
        if "shares its sign with" in m:
            down.append(m.split(", which")[0] + ". Many authorities read a companion planet as diluting this particular combination.")
    seen, out_up, out_down = set(), [], []
    for lst, out in ((up, out_up), (down, out_down)):
        for x in lst:
            if x not in seen:
                seen.add(x)
                out.append(x)
    return out_up, out_down


def _timing(bundle: dict, planets: list[str], now: datetime) -> list[str]:
    run = running(bundle["dasha"], now)
    out = []
    if run:
        live = [(lvl, run[lvl]) for lvl in ("mahadasha", "antardasha") if run[lvl]["lord"] in planets]
        if live:
            out.append("It is active now. " + " ".join(f"{x['lord']} rules the running {lvl.capitalize()}, until {_date(x['end'])}." for lvl, x in live))
    for md in bundle["dasha"]["mahadashas"]:
        if md["lord"] in planets and md["start"] > now.isoformat() and len(out) < 3:
            out.append(f"The {md['lord']} Mahadasha, from {_date(md['start'])} to {_date(md['end'])}, is the long period in which it comes most to the fore.")
            break
    nxt = [u for u in upcoming(bundle["dasha"], now, 10.0) if u["antardasha"] in planets and not u["is_current"]]
    if nxt:
        u = nxt[0]
        out.append(f"The next shorter period that brings it forward is {u['mahadasha']} Mahadasha, {u['antardasha']} Antardasha, from {_date(u['start'])} to {_date(u['end'])}.")
    if not out:
        out.append("No period of the planets involved falls in the next ten years, so it stays in the background for now.")
    return out


def _in_chart(c: dict, y: dict, states: list[dict]) -> list[str]:
    """Why this yoga matters in this chart. Its own logic for each kind of combination."""
    rid, pts = y["rule_id"], []
    by = {s["planet"]: s for s in states}
    seats = sorted({s["house"] for s in states})
    owned = sorted({h for s in states for h in s["owns"]})
    if rid in ("YOGA_RAJA", "YOGA_DHANA"):
        for s in states:
            if s["owns"]:
                pts.append(f"{_n(s['planet'], True)} looks after {_hp(s['owns'])} in your chart and sits in the {_o(s['house'])} house of {R.HOUSE_PLAIN[s['house']]}.")
        link = "conjunction" if "conjunction" in y.get("chart_facts", "") else "an exchange of signs" if "exchange" in y.get("chart_facts", "") else "mutual aspect" if "mutual aspect" in y.get("chart_facts", "") else "their link"
        what = "the houses of action with the houses of fortune" if rid == "YOGA_RAJA" else "the houses of savings, income and fortune"
        pts.append(f"The combination joins {what} through {link}. In your chart that means {_hp(owned)} are tied together, and the result is felt mainly where the planets sit, in matters of {_hp(seats)}.")
    elif rid == "YOGA_VIPARITA_RAJA":
        for form, (house, gift) in VIPARITA.items():
            p = c["houses"][house[:-2]]["lord"]
            if c["planets"][p]["house"] in (6, 8, 12):
                pts.append(f"{'Yours is' if not pts else 'You also have'} the {form} form. The lord of the {house} house, {p}, sits in the {_o(c['planets'][p]['house'])} house, itself a house of difficulty, so one difficult factor is contained by another. It is associated with {gift}.")
    elif rid in ("YOGA_RUCHAKA", "YOGA_BHADRA", "YOGA_HAMSA", "YOGA_MALAVYA", "YOGA_SHASHA"):
        s = states[0]
        pts.append(f"{_n(s['planet'], True)} is strong in {s['sign']} and stands in the {_o(s['house'])} house, one of the four pillars of the chart. Its qualities therefore colour {R.HOUSE_PLAIN[s['house']]} directly.")
        if s["owns"]:
            pts.append(f"It also looks after {_hp(s['owns'])}, so those matters share in its strength.")
    elif rid == "YOGA_GAJAKESARI":
        j, m = by.get("Jupiter"), by.get("Moon")
        if j and m:
            pts.append(f"Jupiter is in your {_o(j['house'])} house and the Moon in your {_o(m['house'])}, a quarter turn or half turn apart. Jupiter's judgment steadies the Moon's mind, and the two colour {_hp(sorted({j['house'], m['house']}))}.")
            pts.append(f"For your rising sign Jupiter looks after {_hp(j['owns'])} and the Moon {_hp(m['owns'])}, so those are the matters that benefit.")
    elif rid in ("YOGA_BUDHADITYA", "YOGA_CHANDRA_MANGALA"):
        h = states[0]["house"]
        a, b = states[0]["planet"], states[1]["planet"]
        pts.append(f"{_n(a, True)} and {_n(b)} are together in your {_o(h)} house, so the combination works through {R.HOUSE_PLAIN[h]}.")
        pts.append(f"Between them they look after {_hp(owned)} for your rising sign, and those matters are drawn into it.")
    elif rid == "YOGA_PARIVARTANA":
        pts.append(f"{_cap(_join(_n(s['planet']) for s in states))} sit in each other's signs. Each acts as host to the other, so {_hp(seats)} become closely linked, and what happens in one tends to move the other.")
    elif rid == "FACT_VARGOTTAMA":
        pts.append(f"{y.get('chart_facts', '')} A point that keeps its sign in the Navamsa is read as steadier and more reliable in what it gives.")
    elif rid in ("LAGNA_LORD_STRONG", "LAGNA_LORD_WEAK"):
        s = states[0]
        pts.append(f"{_n(s['planet'], True)} rules your rising sign and so stands for you in the chart. It sits in the {_o(s['house'])} house of {R.HOUSE_PLAIN[s['house']]}, in {s['sign']}.")
    helpful = [s["planet"] for s in states if s["functional"] == "favourable"]
    mixed = [s["planet"] for s in states if "challenging" in s["functional"]]
    if helpful and rid not in ("FACT_VARGOTTAMA",):
        pts.append(f"{_cap(_join(_n(p) for p in helpful))} {'is' if len(helpful) == 1 else 'are'} among the helpful planets for your rising sign, which suits this combination.")
    if mixed and rid not in ("YOGA_VIPARITA_RAJA", "FACT_VARGOTTAMA"):
        pts.append(f"{_cap(_join(_n(p) for p in mixed))} also {'carries' if len(mixed) == 1 else 'carry'} more demanding duties for your rising sign, so what {'it gives' if len(mixed) == 1 else 'they give'} here comes with strings attached.")
    return [p for p in pts if p]


def _in_life(c: dict, y: dict, states: list[dict], rule: Optional[dict]) -> list[str]:
    rid = y["rule_id"]
    seats = sorted({s["house"] for s in states})
    areas = [AREAS[a]["label"] for a in (rule or {}).get("areas", []) if a in AREAS]
    out = []
    if seats:
        out.append(f"In practice its theme, {THEME.get(rid, 'support')}, is most likely to be met {_join(WAY[h] for h in seats[:2])}.")
    if areas:
        out.append(f"It bears most on {_join(areas[:3])}. Those readings take it into account.")
    lead = max(states, key=lambda s: synthesis.RANK[s["verdict"]]) if states else None
    if lead and rid not in ("FACT_VARGOTTAMA",):
        out.append(f"The planet best placed to deliver it is {_n(lead['planet'])}, so its manner, {STYLE[lead['planet']]}, is the one that tends to bring the result.")
    return out


def yogas(bundle: dict, now: datetime) -> dict:
    c = bundle["analysis"]
    audit = guide.yoga_audit(bundle)
    rules = {r["rule_id"]: r for r in bundle["rules"]}
    est = []
    for y in audit:
        if y["status"] != guide.ESTABLISHED:
            continue
        planets = [p for p in y["planets"] if p in c["planets"]]
        states = [_planet_state(c, p) for p in planets]
        tier = _tier(states, y["modifiers"]) if states else "qualified"
        up, down = _limits(c, states, y["modifiers"], THEME.get(y["rule_id"], "its result"))
        est.append({"rule_id": y["rule_id"], "name": y["name"], "status": TIER_WORDS[tier], "tier": tier, "planets": planets,
                    "traditional": R.YOGA_PLAIN.get(y["rule_id"], y["traditional_result"]),
                    "in_chart": _in_chart(c, y, states), "in_life": _in_life(c, y, states, rules.get(y["rule_id"])),
                    "strengthens": up, "limits": down, "timing": _timing(bundle, planets, now) if planets else [],
                    "reasoning": {"rule": y["rule"], "conditions": [f"{x['label']}. {x['text']}." for x in y["conditions"]], "roles": y["functional_role"],
                                  "noted": y["modifiers"], "facts": y.get("chart_facts", ""), "disputed": y.get("disputed", "")},
                    "_states": states})
    est.sort(key=lambda e: (["well supported", "qualified", "weakened"].index(e["tier"]), KIND_RANK.get(e["rule_id"], 2)))
    # Each planet's condition is one fact, however many combinations it enters.
    share = {}
    for e in est:
        for p in e["planets"]:
            share.setdefault(p, []).append(e["name"])
    shared = {p: v for p, v in share.items() if len(v) > 1}
    for i, e in enumerate(est):
        place = ("the leading combination in your chart" if i == 0 and e["tier"] != "weakened" else "a secondary support" if e["tier"] == "well supported"
                 else "present, and worth knowing about, though it is not a main driver" if e["tier"] == "qualified" else "present in form, with its practical effect held back")
        why = {"well supported": "the planets that form it are in good condition", "qualified": "it is formed cleanly but the planets involved carry some qualifications",
               "weakened": "the planets that form it are under real strain"}[e["tier"]]
        other = {}
        for p in e["planets"]:
            for n in shared.get(p, []):
                if n != e["name"]:
                    other.setdefault(n, []).append(_n(p))
        also = [f"{_join(ps)} also {'takes' if len(ps) == 1 else 'take'} part in {n}" for n, ps in other.items()]
        e["why"] = why
        e["expression"] = {"well supported": "prominent", "qualified": "moderate", "weakened": "limited"}[e["tier"]]
        e["in_life"] = [SIGNIF.get(e["rule_id"], e["traditional"]), EXPRESSION[e["expression"]]] + [x for x in e["in_life"] if not x.startswith("The planet best placed")][:2]
        e["conclusion"] = (f"{e['name']} is {place}, because {why}. What it contributes is {THEME.get(e['rule_id'], 'support')}"
                           + (f", most visibly in matters of {_hp(sorted({s['house'] for s in e['_states']}))}." if e["_states"] else ".")
                           + f" Its expression in your life is likely to be {e['expression']}."
                           + (f" Note that {_join(also)}, so this is the same planetary strength seen from another side, not a separate helping of it." if also else ""))
        del e["_states"]
    told: dict = {}
    for e in est:
        for part in ("strengthens", "limits"):
            fresh, again = [], set()
            for line in e[part]:
                if line in told:
                    again.add(told[line])
                else:
                    told[line] = e["name"]
                    fresh.append(line)
            if again:
                fresh.append(f"The same condition of the planets involved is set out under {_join(sorted(again))} and is not repeated here.")
            e[part] = fresh
    partial = []
    for y in audit:
        if y["status"] == guide.PARTIAL:
            missing = [x["text"] for x in y["conditions"] if not x["met"]]
            partial.append({"rule_id": y["rule_id"], "name": y["name"], "status": "Partly formed",
                            "text": (y.get("disputed") or (f"One part of the rule holds and another does not. Not met: {missing[0]}." if missing else y.get("deciding", "")))
                                    + " It is not counted as an established yoga and no reading relies on it."})
    skipped = [{"name": y["name"], "text": (y.get("chart_facts") or "") + " It has not been evaluated, which is different from being absent."} for y in audit if y["status"] == guide.NOT_EVALUATED]
    absent = [y["name"] for y in audit if y["status"] == guide.NOT_ESTABLISHED]
    syn = []
    if est:
        n = {t: sum(1 for e in est if e["tier"] == t) for t in ("well supported", "qualified", "weakened")}
        syn.append(f"{len(est)} combination{'s are' if len(est) != 1 else ' is'} established in your chart. "
                   + _cap(_join([f"{v} {'is' if v == 1 else 'are'} {t}" for t, v in n.items() if v])) + ".")
        for p, names in shared.items():
            st = _planet_state(c, p)
            cond = "in good condition, which lifts all of them together" if st["verdict"] == "firm" else "under strain, which holds all of them back together" if st["verdict"] in ("weak", "qualified") else "in ordinary condition"
            syn.append(f"{_n(p, True)} takes part in {_join(names)}. It is {cond}. These are not separate strengths to be added up. They are one planet's influence showing in several ways.")
        seats = {}
        for e in est:
            for s in e["planets"]:
                seats.setdefault(c["planets"][s]["house"], set()).add(e["name"])
        for h, names in sorted(seats.items()):
            if len(names) > 1:
                syn.append(f"{_join(sorted(names))} {'both' if len(names) == 2 else 'all'} work through your {_o(h)} house, so {R.HOUSE_PLAIN[h]} is where the combinations in this chart concentrate.")
        lead = est[0]
        syn.append(f"Taken as a whole, the pattern is led by {lead['name']}, and its main theme is {THEME.get(lead['rule_id'], 'support')}."
                   if lead["tier"] != "weakened" else "Taken as a whole, the combinations are present in form but none is strongly placed, so they add colour to the chart more than they drive it.")
    else:
        syn.append("None of the combinations tested is fully formed in your chart. That is common, and the reading then rests on the houses, their lords and the periods, which is where most of a chart's meaning lies in any case.")
    return {"established": est, "partial": partial, "not_evaluated": skipped, "not_established": absent, "synthesis": syn,
            "note": "The rules applied are those commonly taught in Parashari Jyotisha. How each is applied, and where authorities differ, is set out under Methodology."}


# ---------------------------------------------------------------- life areas

def _domain(bundle: dict, key: str, syn: dict) -> list[str]:
    """What is particular to this subject. Each area asks its own question of the chart."""
    c = bundle["analysis"]
    lord = syn["lords"][0]
    out = []
    if key == "career":
        out.append(f"The planet in charge of your work is {_n(lord['planet'])}, which is associated with {WORK_BY_PLANET[lord['planet']]}. With it placed in the {_o(lord['house'])} house, the work is likely to develop {WAY[lord['house']]}.")
    elif key == "wealth":
        l12 = c["houses"]["12"]["lord"]
        e12 = c["planets"][l12]
        out.append(f"Three things are read separately here. What you keep, from the 2nd house. What you earn, from the 11th. What goes out, from the 12th, whose lord {_n(l12)} sits in your {_o(e12['house'])} house, so spending tends to follow matters of {R.HOUSE_PLAIN[e12['house']]}.")
    elif key == "marriage":
        h7 = c["houses"]["7"]
        out.append(f"The 7th house falls in {h7['sign']} ({ENGLISH[h7['sign']]}), which describes a partner who is {SIGN_TRAITS[h7['sign']]}."
                   + "".join(f" {_n(o, True)} in that house adds the picture of {PARTNER_BY_PLANET[o]}." for o in h7["occupants"][:2]))
        e = c["planets"][lord["planet"]]
        if lord["planet"] in PLANETS7:
            out.append(f"In the Navamsa, the chart read for marriage, {_n(lord['planet'])} is in {e['navamsa_sign']}, {e['navamsa_dignity']['status']}"
                       + (", which backs the birth chart." if e["navamsa_dignity"]["strength"] >= 1 else ", which tempers the birth chart." if e["navamsa_dignity"]["strength"] < 0 else "."))
    elif key == "parents":
        h4, h9 = c["houses"]["4"], c["houses"]["9"]
        out.append(f"Mother and father are read apart. Your mother and home life are shown by the 4th house and the Moon, your father and guidance by the 9th house and the Sun. "
                   f"The Moon is in your {_o(c['planets']['Moon']['house'])} house and the Sun in your {_o(c['planets']['Sun']['house'])}, so the two relationships need not look alike.")
    elif key == "home":
        out.append(f"Property and comfort are read from the 4th house itself. Its lord {_n(lord['planet'])} sits in your {_o(lord['house'])} house, so where you settle and what you own tends to be shaped {WAY[lord['house']]}.")
    elif key == "education":
        m = c["planets"]["Mercury"]
        out.append(f"How you learn is shown by Mercury, in your {_o(m['house'])} house in {m['sign']}. That suggests learning {WAY[m['house']]}, with a mind that works by {STYLE['Mercury']}.")
    elif key == "children":
        j = c["planets"]["Jupiter"]
        out.append(f"Jupiter, which stands for children in every chart, is in your {_o(j['house'])} house. The experience of raising and guiding the young is therefore linked with {R.HOUSE_PLAIN[j['house']]}.")
    elif key == "health":
        out.append(f"Your rising sign is {c['lagna']['sign']} ({ENGLISH[c['lagna']['sign']]}). Its ruler {_n(lord['planet'])} stands for your constitution, and its manner is {STYLE[lord['planet']]}. Looking after yourself tends to work best in that same manner.")
    elif key == "foreign":
        r = c["planets"]["Rahu"]
        out.append(f"Rahu, which is read for what is foreign or unfamiliar, is in your {_o(r['house'])} house, so contact with other places and cultures tends to come {WAY[r['house']]}.")
    elif key == "spirituality":
        k = c["planets"]["Ketu"]
        out.append(f"Ketu, read for detachment and inner life, is in your {_o(k['house'])} house. The pull inward is therefore felt in matters of {R.HOUSE_PLAIN[k['house']]}.")
    elif key == "courage":
        m = c["planets"]["Mars"]
        out.append(f"Mars, the planet of drive, is in your {_o(m['house'])} house in {m['sign']}, so your initiative shows most {WAY[m['house']]}.")
    elif key in ("friends", "fortune", "love", "obstacles"):
        out.append(f"For {FOCUS[key]}, the ruling planet {_n(lord['planet'])} sits in your {_o(lord['house'])} house, so this side of life tends to unfold {WAY[lord['house']]}.")
    return out


def _area(bundle: dict, key: str, now: datetime, age: float, yoga_names: dict) -> dict:
    """One life area. The personal reading comes first. The placements it rests on are kept as the first part of the optional reasoning."""
    r = area_reading(bundle, key, now)
    m = area_main(bundle, key, r, now)
    syn = r["synthesis"]
    p = personal.area(bundle, key, syn, r, yoga_names, THEME, now, age)
    how = {"heading": "How the chart is read here", "points": syn["lord_parts"] + _domain(bundle, key, syn) + syn["karaka_parts"] + [syn["close"]]}
    take = p["overall"]
    if key == "health":
        take += " This is not medical advice."
    if key == "wealth":
        take += " This is not financial advice."
    return {**m, **p, "reasoning": [how] + list(m["reasoning"]), "suggests": p["interpretation"], "takeaway": take, "version": VERSION}


# ---------------------------------------------------------------- overview and periods

def build(bundle: dict, now: Optional[datetime] = None) -> dict:
    """The canonical interpretation of this chart. Built once for a given day and engine version, and reused by every feature."""
    now = now or datetime.now(timezone.utc)
    stamp = now.date().isoformat()
    cached = bundle.get("_interpretation")
    if cached and cached["as_of"] == stamp and cached["version"] == VERSION:
        return cached
    from . import memory
    began = memory.time.monotonic()
    memory.log("interpretation_start", version=VERSION)
    age = personal.age_at(bundle, now)
    yg = yogas(bundle, now)
    names = {e["rule_id"]: e["name"] for e in yg["established"]}
    areas = {k: _area(bundle, k, now, age, names) for k in AREAS}
    per = personal.periods(bundle, areas, yg, now, age)
    out = {"version": VERSION, "as_of": stamp, "fingerprint": bundle["record"]["fingerprint"][:16], "age": int(age), "stage": personal.stage(age), "areas": areas, "yogas": yg,
           "periods": per, "overview": personal.overview(bundle, areas, yg, per, ORDER),
           "planets": {n: personal.planet(bundle, n, yg, now) for n in bundle["analysis"]["planets"]}, "note": GENERAL_NOTE}
    bundle["_interpretation"] = out
    memory.log("interpretation_end", version=VERSION, ms=round((memory.time.monotonic() - began) * 1000))
    return out
