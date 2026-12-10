"""Plain English reading blocks. Planets, yogas, luck, current period and outlook.

Every sentence is assembled from calculated chart facts and the fixed tables in
consult.py. Nothing here computes astronomy and nothing is free text from a model.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from .analysis import GRAHAS, PLANETS
from .dasha import running, upcoming

STANDS_FOR = {
    "Sun": "confidence, vitality, father and authority", "Moon": "the mind, emotions and mother",
    "Mars": "energy, courage, siblings and property", "Mercury": "intellect, speech, learning and business",
    "Jupiter": "wisdom, teachers, children, wealth and good fortune", "Venus": "love, marriage, comforts and the arts",
    "Saturn": "discipline, hard work, patience and long term results", "Rahu": "ambition, foreign and unconventional matters",
    "Ketu": "detachment, spirituality and letting go",
}
HOUSE_PLAIN = {
    1: "your own self and health", 2: "family and savings", 3: "siblings and personal effort", 4: "home and mother",
    5: "children and learning", 6: "daily work and health challenges", 7: "marriage and partnership", 8: "sudden changes",
    9: "luck, father and guidance", 10: "career and public standing", 11: "income and friends", 12: "expenses and foreign lands",
}
STRENGTH_WORDS = {
    "exalted": "at its very strongest (exalted)", "moolatrikona": "in a sign of special strength", "own sign": "in its own sign, where it is strong",
    "friend's sign": "comfortable, in a friendly sign", "neutral sign": "average in strength, in a neutral sign",
    "enemy's sign": "uncomfortable, in an unfriendly sign", "debilitated": "at its weakest (debilitated)", "not assigned": "not rated for strength",
}
YOGA_PLAIN = {
    "YOGA_GAJAKESARI": "A well known combination of Jupiter and the Moon. It is associated with good judgment, a respected name and lasting goodwill.",
    "YOGA_BUDHADITYA": "The Sun and Mercury together. It is associated with a sharp mind, clear speech and skill with ideas.",
    "YOGA_CHANDRA_MANGALA": "The Moon and Mars together. It is associated with drive to earn and an enterprising nature.",
    "YOGA_RUCHAKA": "A strong Mars in a key position, one of five combinations of a great person. It is associated with courage, energy and leadership.",
    "YOGA_BHADRA": "A strong Mercury in a key position, one of five combinations of a great person. It is associated with intelligence, learning and fine speech.",
    "YOGA_HAMSA": "A strong Jupiter in a key position, one of five combinations of a great person. It is associated with wisdom, good character and respect.",
    "YOGA_MALAVYA": "A strong Venus in a key position, one of five combinations of a great person. It is associated with comfort, charm and a happy home life.",
    "YOGA_SHASHA": "A strong Saturn in a key position, one of five combinations of a great person. It is associated with authority, discipline and staying power.",
    "YOGA_RAJA": "A combination for success and status. It forms when the planets in charge of the action parts of the chart join the planets in charge of the fortune parts. It is associated with rising position and recognition, most of all during the periods of the planets involved.",
    "YOGA_DHANA": "A combination for wealth. It forms when the planets in charge of income, savings and fortune are linked. It is associated with building wealth, most of all during the periods of the planets involved.",
    "YOGA_VIPARITA_RAJA": "A combination of gain through difficulty. It is associated with setbacks that turn into an advantage, or success that follows a hard stretch.",
    "YOGA_PARIVARTANA": "Two planets sitting in each other's signs. It is associated with a strong tie between the two parts of life they govern.",
    "FACT_VARGOTTAMA": "The same sign in the main chart and the finer Navamsa chart. It is associated with extra strength and steadiness.",
    "LAGNA_LORD_STRONG": "The ruling planet of the rising sign is well placed. It is associated with good vitality, confidence and the ability to recover.",
    "LAGNA_LORD_WEAK": "The ruling planet of the rising sign is under strain. It is associated with needing more effort to keep up energy and direction.",
}


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def day(iso: str) -> str:
    d = datetime.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def age_at(bundle: dict, iso: str) -> float:
    birth = datetime.fromisoformat(bundle["dasha"]["birth"])
    return round(max((datetime.fromisoformat(iso) - birth).days / 365.25, 0.0), 1)


def houses_plain(owned: list[int]) -> str:
    return " and ".join(HOUSE_PLAIN[h] for h in owned)


def strength_sentence(e: dict) -> str:
    out = f"{e['name']} is {STRENGTH_WORDS[e['dignity']['status']]}"
    extra = []
    if e.get("combust", {}).get("is_combust"):
        extra.append("it is very close to the Sun, which weakens it")
    if e.get("retrograde"):
        extra.append("it is retrograde, which is associated with working in an inward or unusual way")
    if e.get("vargottama"):
        extra.append("it holds the same sign in the finer Navamsa chart, a mark of extra steadiness")
    return out + (". Also, " + ", and ".join(extra) if extra else "") + "."


def tone(e: dict) -> str:
    """Supportive, mixed or demanding. A fixed score from lordship and strength."""
    score = 0
    label = e.get("functional", {}).get("label", "")
    if label in ("favourable", "most favourable"):
        score += 1
    elif label in ("challenging", "mildly challenging"):
        score -= 1
    st = e["dignity"]["strength"]
    if st >= 2:
        score += 1
    elif st <= -3:
        score -= 1
    if e.get("combust", {}).get("is_combust"):
        score -= 1
    return "supportive" if score >= 1 else "demanding" if score <= -1 else "mixed"


TONE_TEXT = {
    "supportive": "This is likely to be a generally supportive period, when effort is rewarded.",
    "mixed": "This is likely to be a mixed period, with progress in some matters and tests in others.",
    "demanding": "This is likely to be a more demanding period that asks for patience and steady effort.",
}
PLANET_TONE = {
    "supportive": "Its periods are likely to be generally supportive, with effort rewarded.",
    "mixed": "Its periods are likely to be mixed, with progress in some matters and tests in others.",
    "demanding": "Its periods are likely to be more demanding and to ask for patience and steady effort.",
}


def themes(c: dict, planet: str) -> str:
    e = c["planets"][planet]
    hs = list(dict.fromkeys(e.get("owns_houses", []) + [e["house"]]))
    return ", ".join(HOUSE_PLAIN[h] for h in hs)


def planet_blocks(bundle: dict) -> list[dict]:
    c = bundle["analysis"]
    p = c["planets"]
    strong = [n for n in PLANETS if p[n]["dignity"]["strength"] >= 2]
    weak = [n for n in PLANETS if n not in strong and (p[n]["dignity"]["strength"] <= -3 or p[n].get("combust", {}).get("is_combust"))]
    middle = [n for n in PLANETS if n not in strong and n not in weak]
    fav = [n for n in PLANETS if p[n]["functional"]["label"] in ("favourable", "most favourable")]
    hard = [n for n in PLANETS if p[n]["functional"]["label"] in ("challenging", "mildly challenging")]
    other = [n for n in PLANETS if n not in fav and n not in hard]
    lagna = c["lagna"]["sign"]
    blocks = []
    blocks.append({"heading": "Your strongest planets", "points":
                   [f"{strength_sentence(p[n])} It stands for {STANDS_FOR[n]}, so these matters may come more easily to you." for n in strong]
                   or ["No planet is exalted or in its own sign in this chart. Jyotisha reads the planets as working at ordinary strength, which is common."]})
    if weak:
        blocks.append({"heading": "Planets that need care", "points":
                       [f"{strength_sentence(p[n])} It stands for {STANDS_FOR[n]}, so these matters may ask for more effort and patience." for n in weak]})
    if middle:
        blocks.append({"heading": "Planets of ordinary strength", "points": [strength_sentence(p[n]) for n in middle]})
    blocks.append({"heading": f"Helpful planets for your rising sign ({lagna})", "points":
                   [f"{n} is {p[n]['functional']['label']} for you. It is in charge of {houses_plain(p[n]['owns_houses'])}. Its periods are the ones the chart points to to bring growth." for n in fav]
                   or ["No planet is rated clearly favourable by house rulership alone."]})
    if hard:
        blocks.append({"heading": "Planets that bring challenges", "points":
                       [f"{n} is {p[n]['functional']['label']} for you. It is in charge of {houses_plain(p[n]['owns_houses'])}. Its periods tend to bring tests that build strength." for n in hard]})
    if other:
        blocks.append({"heading": "Neutral or mixed planets", "points":
                       [f"{n} is {p[n]['functional']['label']} for you. It is in charge of {houses_plain(p[n]['owns_houses'])}." for n in other]})
    blocks.append({"heading": "Rahu and Ketu", "points": [
        f"Rahu sits in the part of the chart for {HOUSE_PLAIN[p['Rahu']['house']]}, where the chart points to strong ambition and unusual experiences.",
        f"Ketu sits in the part of the chart for {HOUSE_PLAIN[p['Ketu']['house']]}, where the chart points to detachment and a search for deeper meaning.",
        "These two are always opposite each other. They are read through the planets they sit with, not as good or bad on their own."]})
    return blocks


def yoga_block(bundle: dict) -> dict:
    pts = []
    for r in bundle["rules"]:
        pts.append(f"{r['name']}. {YOGA_PLAIN.get(r['rule_id'], r['traditional_result'])}")
    if not pts:
        pts = ["None of the 15 combinations in the library is fully formed in this chart. That is common and is not a bad sign."]
    else:
        pts.append("A combination is listed only when every one of its conditions is met in your chart. Jyotisha says a combination gives its results mainly during the periods of the planets involved.")
    return {"heading": "Special combinations in your chart (yogas)", "points": pts}


def period_block(bundle: dict, now: Optional[datetime] = None) -> Optional[dict]:
    c = bundle["analysis"]
    run = running(bundle["dasha"], now)
    if not run:
        return None
    md, ad = run["mahadasha"], run["antardasha"]
    em, ea = c["planets"][md["lord"]], c["planets"][ad["lord"]]
    pts = [
        f"You are in the Mahadasha of {md['lord']}, which runs until {day(md['end'])}, when you will be about {age_at(bundle, md['end']):g}.",
        f"{md['lord']} stands for {STANDS_FOR[md['lord']]}. In your chart it brings forward {themes(c, md['lord'])}. {TONE_TEXT[tone(em)]}",
        f"Inside it, the current Antardasha is {ad['lord']}, until {day(ad['end'])}. It brings forward {themes(c, ad['lord'])}. {TONE_TEXT[tone(ea)]}",
    ]
    return {"heading": "Where you are now", "points": pts}


def outlook_blocks(bundle: dict, now: Optional[datetime], years: float) -> list[dict]:
    c, t = bundle["analysis"], bundle.get("transits")
    rows = upcoming(bundle["dasha"], now, years)
    pts = []
    for u in rows:
        e = c["planets"][u["antardasha"]]
        when = ("Now until " if u["is_current"] else f"{day(u['start'])} to ") + day(u["end"])
        pts.append(f"{when} (age {age_at(bundle, u['start']):g} to {age_at(bundle, u['end']):g}). {u['mahadasha']} Mahadasha, {u['antardasha']} Antardasha. "
                   f"The focus turns to {themes(c, u['antardasha'])}. {TONE_TEXT[tone(e)]}")
    blocks = [{"heading": f"The next {years:g} years, period by period", "points": pts}]
    if t:
        tp = []
        sat, jup = t["positions"]["Saturn"], t["positions"]["Jupiter"]
        tp.append(f"Saturn, the planet of discipline, is passing through the part of your chart for {HOUSE_PLAIN[sat['house_from_lagna']]}. That area may ask for patience and steady work.")
        tp.append(f"Jupiter, the planet of growth, is passing through the part of your chart for {HOUSE_PLAIN[jup['house_from_lagna']]}. That area may open up.")
        ss = t["sade_sati"]
        if ss["active"]:
            tp.append("You are in Sade Sati, the seven and a half year stretch when Saturn passes over the Moon sign. It is associated with a time of pressure, responsibility and growing up. It is not a prediction of any particular event.")
        else:
            tp.append("You are not in Sade Sati, the seven and a half year stretch when Saturn passes over the Moon sign.")
        for i in t["ingresses"][:6]:
            tp.append(f"On {day(i['at'])}, {i['planet']} moves into {i['enters']}, the part of your chart for {HOUSE_PLAIN[i['house_from_lagna']]}.")
        blocks.append({"heading": "Slow moving planets right now", "points": tp})
    blocks.append({"heading": "How to read this", "points": [
        "The periods come from your birth star and show which planets are active. They carry more weight than the passing planets.",
        "Dates are exact boundaries of the periods. They are not dates of events."]})
    return blocks


def luck_block(bundle: dict, fortune_meaning: str) -> dict:
    c = bundle["analysis"]
    h9 = c["houses"]["9"]
    lord, jup = c["planets"][h9["lord"]], c["planets"]["Jupiter"]
    pts = [fortune_meaning,
           f"The planet in charge of your luck is {h9['lord']}. {strength_sentence(lord)}",
           f"Jupiter is the natural planet of good fortune. {strength_sentence(jup)}"]
    if h9["occupants"]:
        pts.append(f"{', '.join(h9['occupants'])} sit{'s' if len(h9['occupants']) == 1 else ''} in the luck part of your chart and colour{'s' if len(h9['occupants']) == 1 else ''} how it shows up.")
    return {"heading": "Luck and fortune", "points": pts}


# What each life area is about, in everyday words. Shown first, before anything about the chart.
AREA_REPRESENTS = {
    "health": "Your physical constitution, energy and temperament, and how readily you bounce back.",
    "career": "The work you do, how you grow in it, and the recognition and responsibility it brings.",
    "wealth": "What you earn, what you manage to save, and how stable your finances feel over time.",
    "marriage": "Marriage and long term partnership, and the kind of bond you build with a spouse.",
    "love": "Romance, attraction and the close relationships that matter to you outside of family.",
    "children": "Children and the experience of raising and guiding them, and what you create and pass on.",
    "education": "How you learn, your studies and the knowledge and skills you build through life.",
    "home": "Where you live, the comfort of your home, and property, land and vehicles.",
    "parents": "Your relationship with your parents, family connections, home environment and the support you receive from family.",
    "courage": "Your initiative and confidence to act, and your relationships with brothers and sisters.",
    "friends": "Your friendships and wider circle, and the help, openings and gains that come through people you know.",
    "fortune": "The help that arrives at the right time, mentors and guides, and your sense of purpose.",
    "obstacles": "The setbacks, debts and disputes life brings, and your capacity to work through them and recover.",
    "foreign": "Travel, time spent far from where you were born, and connections with other countries and cultures.",
    "spirituality": "Your inner life, faith or reflection, and what gives your life meaning beyond the everyday.",
}
