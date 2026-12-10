"""Plain language layer. Everything here explains values the engine has already calculated.

Nothing in this module calculates a position, a period or a yoga condition of its own. It reads the bundle
and turns it into three things a newcomer can use.

    glossary      22 terms. A one sentence meaning, the traditional meaning, and where the term shows in this chart.
    simple cards  What a planet, a life area or a Dasha level means in everyday words, with the chart fact beside it.
    yoga audit    Every yoga rule with each condition marked met or not met, what modifies it, and a classification.

Practical examples are illustrations of the reasoning. They never state that an event happened or will happen.
"""
from __future__ import annotations

from . import reading as R
from .analysis import DUSTHANAS, KENDRAS, TRIKONAS
from .rules import RULES, SOURCE_NOTE
from .vargas import VARGAS
from .zodiac import RASHIS

PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
ESTABLISHED, PARTIAL, NOT_ESTABLISHED, NOT_EVALUATED = "Established under the selected rule", "Partially met", "Not established", "Not evaluated"
ILLUSTRATION = "This is an illustration of how the reasoning works. It does not say that anything happened or will happen."


def _ord(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _lord_of(c: dict, house: int) -> str:
    return c["houses"][str(house)]["lord"]


# ---------------------------------------------------------------- dignity in everyday words

DIGNITY_SIMPLE = {
    "exalted": "is in the sign where tradition says it works at its best. This is called exaltation",
    "moolatrikona": "is in a sign tradition treats as almost as strong as its own home. This is called Moolatrikona",
    "own sign": "is in a sign it rules, like a person in their own house. Tradition reads this as comfortable and steady",
    "friend's sign": "is in a sign ruled by a planet it gets along with. Tradition reads this as fairly comfortable",
    "neutral sign": "is in a sign that neither helps nor hinders it. Tradition reads this as average",
    "enemy's sign": "is in a sign ruled by a planet it does not get along with. Tradition reads this as needing more effort",
    "debilitated": ("is in the sign where tradition says it is least comfortable. This is called debilitation. "
                    "It is one factor among many and does not by itself mean a weak person or a poor outcome"),
    "not assigned": "has no dignity assigned in this application, because traditions differ on dignity for Rahu and Ketu",
}


def planet_simple(bundle: dict, name: str) -> list[dict]:
    """Three short cards for one planet. Simple words first, then this chart, then what else to weigh."""
    c = bundle["analysis"]
    if name == "Lagna":
        lg = c["lagna"]
        le = c["planets"][lg["lord"]]
        return [
            {"heading": "In simple words", "text": "The Lagna, or rising sign, is the sign that was rising on the eastern horizon at the moment and place of your birth. "
                                                   "Every house in the chart is counted from it, so it is the starting point of the whole reading."},
            {"heading": "In your chart", "text": f"Your Lagna is {lg['sign']}. {lg['sign']} is ruled by {lg['lord']}, which makes {lg['lord']} the planet an astrologer looks at first. "
                                                 f"{lg['lord']} sits in your {_ord(le['house'])} house, the house of {R.HOUSE_PLAIN[le['house']]}."},
            {"heading": "What else needs to be considered", "text": "The Lagna moves about one degree every four minutes, so it depends on the birth time more than anything else in the chart."},
        ]
    e = c["planets"][name]
    owns = e.get("owns_houses") or []
    cards = [{"heading": "In simple words", "text": f"{name} stands for {R.STANDS_FOR[name]}. Astrologers look at where it sits to see how those themes show up in a life."}]
    here = (f"{name} is in {e['sign']}, in your {_ord(e['house'])} house, the house of {R.HOUSE_PLAIN[e['house']]}. "
            f"It {DIGNITY_SIMPLE[e['dignity']['status']]}.")
    if owns:
        here += f" For your rising sign it also looks after the {' and '.join(_ord(h) for h in owns)} house{'s' if len(owns) > 1 else ''}, {R.houses_plain(owns)}."
    cards.append({"heading": "In your chart", "text": here})
    cards.append({"heading": "A practical example", "text":
                  f"An astrologer reading this would ask how {R.STANDS_FOR[name].split(',')[0]} connects with {R.HOUSE_PLAIN[e['house']]} for you. {ILLUSTRATION}"})
    more = []
    if e.get("retrograde") and name not in ("Rahu", "Ketu"):
        more.append(f"{name} was retrograde, which means it appeared to move backward in the sky. Tradition reads this as turning its themes inward or making them unconventional.")
    if e.get("combust", {}).get("is_combust"):
        more.append(f"{name} is very close to the Sun. This is called combustion, and tradition reads the planet as outshone.")
    if e.get("conjunct"):
        more.append(f"It shares its sign with {', '.join(e['conjunct'])}, so their themes mix.")
    if e.get("aspected_by"):
        more.append(f"It is looked at by {', '.join(e['aspected_by'])}, which adds their influence.")
    more.append("One placement never decides anything by itself. The whole chart is weighed together.")
    cards.append({"heading": "What else needs to be considered", "text": " ".join(more)})
    return cards


# ---------------------------------------------------------------- life areas

AREA_GUIDE = {   # everyday meaning, why these houses. Definitions shown to the reader come from taxonomy.py
    "health": ("your body, temperament and general vitality", "The 1st house is the body itself and the person as a whole. The 6th and 8th are read beside it for strain and recovery"),
    "career": ("your work, vocation and public standing", "The 10th house is action in the world and reputation. The 6th shows service and daily work, and the 2nd and 11th what the work earns"),
    "wealth": ("what you earn, keep and build up over time", "The 2nd house is savings and family resources and the 11th is income and gains. Expenditure is read from the 12th"),
    "marriage": ("marriage, a husband or wife, and committed partnership", "The 7th house is the partner and every one to one partnership. Venus and the Navamsa are read with it"),
    "love": ("romance, attraction and emotional connection", "The 5th house is romance and the heart's inclinations. It is read apart from the 7th house of marriage"),
    "children": ("children and parenthood", "The 5th house is children. Jupiter and the Saptamsa are read with it"),
    "education": ("schooling, higher study, learning and understanding", "The 4th house is formal schooling, the 5th is intelligence, and the 9th is higher learning and teachers"),
    "home": ("your residence, land, vehicles and everyday comforts", "The 4th house is the home, land and vehicles. Mars is read for land and Venus for vehicles and comforts"),
    "parents": ("your mother, father and family bonds", "The 4th house and the Moon are read for the mother, and the 9th house and the Sun for the father"),
    "courage": ("brothers and sisters, your own effort, communication and initiative", "The 3rd house is siblings, courage, skill and self made effort"),
    "friends": ("friendships, networks, supporters and what comes through them", "The 11th house is friends, elder siblings, communities and gains"),
    "fortune": ("the help that arrives unasked, mentors, values and opportunity", "The 9th house is fortune, dharma, the teacher and good guidance"),
    "obstacles": ("debts, disputes, competition, setbacks and how you recover", "The 6th house is obstacles and effort, the 8th sudden change, and the 12th loss and letting go"),
    "foreign": ("long journeys, distant places and living far from where you were born", "The 12th house is distant lands, the 9th long journeys, and the 4th the homeland that is left or kept"),
    "spirituality": ("reflection, devotion, practice and inner growth", "The 9th house is faith and teaching and the 12th is retreat and release"),
}


def _example(key: str, c: dict, areas: dict) -> str:
    """One illustration for an area, written for that area alone and built from its own chart facts."""
    a = areas[key]
    lord = _lord_of(c, a["houses"][0])
    le = c["planets"][lord]
    where = R.HOUSE_PLAIN[le["house"]]
    occ = [p for p, e in c["planets"].items() if e["house"] == a["houses"][0]]
    k0 = a["karakas"][0] if a["karakas"] else lord
    ke = c["planets"][k0]
    text = {
        "health": f"Your Lagna lord {lord} is placed in the house of {where}. A reader might ask whether your energy rises and falls with what happens in that part of life, and plan rest around it.",
        "career": f"With the 10th lord {lord} in the house of {where}, one question worth asking is how much of your working life already runs through {where}.",
        "wealth": f"The 2nd lord {lord} sits in the house of {where}. Someone planning savings could look at whether {where} is where money tends to come from, or where it goes.",
        "marriage": f"The 7th lord {lord} is in the house of {where}. In practice that invites a conversation about how a partnership and {where} are meant to fit together.",
        "love": f"Venus, the significator of affection, is in your {_ord(c['planets']['Venus']['house'])} house. You might notice whether closeness comes most easily through {R.HOUSE_PLAIN[c['planets']['Venus']['house']]}.",
        "children": f"Jupiter, the significator of children, is in your {_ord(c['planets']['Jupiter']['house'])} house. A parent or mentor could reflect on how {R.HOUSE_PLAIN[c['planets']['Jupiter']['house']]} shapes the way they guide someone younger.",
        "education": f"Mercury, read for learning, is in your {_ord(c['planets']['Mercury']['house'])} house. Consider which way of studying fits that, for example discussion, practice or quiet reading.",
        "home": (f"{', '.join(occ)} in the 4th house colours what home means to you." if occ else f"No planet occupies your 4th house, so its lord {lord} carries the subject.") + f" When choosing a place to live, {where} may deserve a place on the list of things to weigh.",
        "parents": f"The Sun is read for the father and the Moon for the mother. Yours are in the {_ord(c['planets']['Sun']['house'])} and {_ord(c['planets']['Moon']['house'])} houses, so the two relationships need not look alike.",
        "courage": f"Mars, read for courage, is in your {_ord(c['planets']['Mars']['house'])} house. Notice where you start things without being asked. Tradition would look at {R.HOUSE_PLAIN[c['planets']['Mars']['house']]} first.",
        "friends": f"The 11th lord {lord} is in the house of {where}. It may be worth asking which circles of people have come to you through {where}.",
        "fortune": f"The 9th lord {lord} sits in the house of {where}. Think of a time when advice from an elder or teacher mattered, and whether {where} was involved.",
        "obstacles": f"Saturn, read for endurance, is in your {_ord(c['planets']['Saturn']['house'])} house. When a plan is interrupted, the traditional counsel tied to this placement is patience in matters of {R.HOUSE_PLAIN[c['planets']['Saturn']['house']]}.",
        "foreign": f"The 12th lord {lord} is in the house of {where}. An offer that would take you far from home could be weighed against what it means for {where}.",
        "spirituality": f"Ketu, read for detachment, is in your {_ord(c['planets']['Ketu']['house'])} house. A quiet practice such as study, service or silence may sit naturally beside {R.HOUSE_PLAIN[c['planets']['Ketu']['house']]}.",
    }[key]
    return f"{text} {ILLUSTRATION}"


def area_simple(bundle: dict, key: str, areas: dict, rating: str) -> dict:
    """The beginner introduction for one life area. What it is, why these houses, this chart, and a practical example."""
    c = bundle["analysis"]
    a = areas[key]
    everyday, why = AREA_GUIDE[key]
    houses = list(a["houses"])
    lines = []
    for h in houses:
        lord = _lord_of(c, h)
        le = c["planets"][lord]
        occ = [p for p, e in c["planets"].items() if e["house"] == h]
        lines.append(f"Your {_ord(h)} house falls in {c['houses'][str(h)]['sign']}, a sign ruled by {lord}. That makes {lord} the planet in charge of this house, "
                     f"called its lord. {lord} sits in your {_ord(le['house'])} house, the house of {R.HOUSE_PLAIN[le['house']]}."
                     + (f" {', '.join(occ)} {'sits' if len(occ) == 1 else 'sit'} in the {_ord(h)} house itself." if occ else " No planet sits in this house, which is common and not a bad sign."))
    practical = _example(key, c, areas)
    meaning = {"Strong supporting indications": "clearly more of the traditional factors found support this area than complicate it",
               "Supporting indications": "the supporting factors outweigh the complicating ones, by a modest margin",
               "Mixed indications": "supporting and complicating factors are close to balanced",
               "Notable challenges or qualifications": "more of the factors found complicate this area than support it",
               "Insufficient evidence for a firm assessment": "the rules in this application find too little to weigh either way"}.get(rating, "the factors are weighed below")
    return {"what": f"This area is about {everyday}.", "definition": areas[key].get("definition", ""),
            "why_houses": f"{why}. In Jyotisha each area of life is read from particular houses, which are the twelve divisions of the chart counted from your rising sign.",
            "in_chart": lines,
            "rating_meaning": f"The label {rating} means {meaning}. It summarises traditional factors. It is not a forecast.",
            "example": practical}


# ---------------------------------------------------------------- Dasha

def dasha_simple(bundle: dict) -> dict:
    c, run = bundle["analysis"], bundle["running"]
    cards = [
        {"heading": "What a Dasha is", "text": "Vimshottari Dasha is a traditional system that divides a life of 120 years into periods, each belonging to one planet. "
                                               "Astrologers use them to see which planet's themes are emphasised at a given time. A period points to emphasis. It does not schedule events."},
        {"heading": "How the three levels work together", "text": "A Mahadasha is a major period lasting 6 to 20 years and sets the background theme. An Antardasha is a sub period inside it, "
                                                                  "lasting months to a few years, and sets the focus within that theme. A Pratyantardasha is a shorter slice inside the Antardasha, "
                                                                  "lasting weeks to months. Read them like year, month and week."},
    ]
    if run:
        def where(lord: str) -> str:
            e = c["planets"][lord]
            rules = f" and looks after the {' and '.join(_ord(h) for h in e['owns_houses'])} house{'s' if len(e['owns_houses']) > 1 else ''}" if e.get("owns_houses") else ""
            return f"{lord} sits in {e['sign']} in your {_ord(e['house'])} house, the house of {R.HOUSE_PLAIN[e['house']]}{rules}"
        md, ad = run["mahadasha"]["lord"], run["antardasha"]["lord"]
        text = f"Your major period is ruled by {md}. {where(md)}. "
        text += (f"The sub period inside it is also ruled by {md}, so the same themes are doubled for now. " if ad == md
                 else f"The sub period inside it is ruled by {ad}. {where(ad)}. ")
        text += "To read this time, an astrologer looks at those houses and at how the two planets relate. Neither period is good or bad by its own name."
        cards.append({"heading": "What is happening in your chart", "text": text})
        nxt = [f"The {ad} Antardasha ends on {R.day(run['antardasha']['end'])}.", f"The {md} Mahadasha ends on {R.day(run['mahadasha']['end'])}."]
        cards.append({"heading": "Upcoming changes", "text": " ".join(nxt) + " Each period begins at the exact moment the one before it ends, with no gap. "
                                                             "Dates are shown in UTC and use a year of 365.25 days."})
    return {"cards": cards}


# ---------------------------------------------------------------- glossary

def glossary(bundle: dict) -> list[dict]:
    """Twenty two terms. Plain meaning, traditional meaning, where it applies in this chart, and the tab that shows it."""
    rec, c, run = bundle["record"], bundle["analysis"], bundle["running"]
    b, lg, moon = rec["birth_identity"], c["lagna"], rec["grahas"]["Moon"]
    p = c["planets"]
    ll = p[lg["lord"]]
    retro = [n for n in PLANETS if p[n].get("retrograde")]
    combust = [n for n in PLANETS if p[n].get("combust", {}).get("is_combust")]
    exalted = [n for n in PLANETS if p[n]["dignity"]["status"] == "exalted"]
    debil = [n for n in PLANETS if p[n]["dignity"]["status"] == "debilitated"]
    conj = sorted({tuple(sorted([n] + list(e["conjunct"]))) for n, e in p.items() if e.get("conjunct")})
    yogas = [r["name"] for r in bundle["rules"] if r["kind"] == "yoga"]
    nav = bundle["vargas"]["9"]["placements"]
    asp = next((n for n in ("Jupiter", "Saturn", "Mars") if p[n].get("aspects_houses")), "Jupiter")

    def row(term, plain, traditional, chart, tab):
        return {"term": term, "plain": plain, "traditional": traditional, "in_your_chart": chart, "tab": tab}

    return [
        row("Rashi", "One of the twelve signs of the zodiac. Used alone, it usually means your Moon sign.",
            "The twelve equal divisions of the sidereal zodiac, each of 30 degrees. Janma Rashi is the sign the Moon occupied at birth.",
            f"Your Janma Rashi is {b['janma_rashi']} ({b['janma_rashi_english']}).", "dashboard"),
        row("Lagna", "Your rising sign, the sign coming up on the eastern horizon when you were born.",
            "The ascendant. The first house begins here and all twelve houses are counted from it.",
            f"Your Lagna is {b['lagna']} ({b['lagna_english']}), at {b['lagna_degrees'].split(chr(39))[0]}′.", "kundli"),
        row("Nakshatra", "One of 27 star groups along the Moon's path. Yours is the one the Moon was in at birth.",
            "The 27 lunar mansions of 13 degrees 20 minutes each. The Janma Nakshatra refines the Moon sign and sets the Dasha sequence.",
            f"Your Janma Nakshatra is {b['janma_nakshatra']}, ruled by {b['nakshatra_lord']}.", "dashboard"),
        row("Pada", "A quarter of a Nakshatra. Each Nakshatra has four.",
            "Each Pada spans 3 degrees 20 minutes and corresponds to one Navamsa sign.",
            f"Your Moon is in Pada {b['nakshatra_pada']} of {b['janma_nakshatra']}.", "dashboard"),
        row("Graha", "A planet in Jyotisha. Nine are used, including the Sun, the Moon and two calculated points.",
            "The nine Grahas are Surya, Chandra, Mangala, Budha, Guru, Shukra, Shani, Rahu and Ketu.",
            f"All nine are placed in your chart. For example, the Sun is in {p['Sun']['sign']}.", "planets"),
        row("Bhava", "A house. One of twelve areas of life, counted from your rising sign.",
            "Whole sign houses are used here. The sign of the Lagna is the 1st Bhava, the next sign the 2nd, and so on.",
            f"Your 1st house is {lg['sign']} and your 10th house is {c['houses']['10']['sign']}.", "kundli"),
        row("House lord", "The planet that rules the sign a house falls in, and so looks after that house.",
            "Bhavesha. The condition and placement of a house lord is read as carrying the affairs of its house.",
            f"Your 1st house is {lg['sign']}, ruled by {lg['lord']}. So {lg['lord']} is your Lagna lord, and it sits in your {_ord(ll['house'])} house.", "planets"),
        row("Dispositor", "The planet that rules the sign another planet is sitting in. It acts like that planet's host.",
            "The lord of the sign occupied by a Graha. The dispositor's strength is read as supporting or limiting its guest.",
            f"Your Moon is in {p['Moon']['sign']}, so its dispositor is {p['Moon']['dispositor']}.", "planets"),
        row("Drishti", "An aspect. A planet's glance onto another house or planet, which adds its influence there.",
            "Every Graha aspects the 7th house from itself. Mars also aspects the 4th and 8th, Jupiter the 5th and 9th, Saturn the 3rd and 10th.",
            f"{asp} aspects your {', '.join(_ord(h) for h in p[asp]['aspects_houses'])} houses.", "planets"),
        row("Conjunction", "Two or more planets in the same sign. Their themes blend.",
            "Yuti. Grahas sharing a Rashi are read together, each colouring the other.",
            ("In your chart " + "; ".join(" and ".join(g) for g in conj) + " share a sign.") if conj else "No two planets share a sign in your chart.", "kundli"),
        row("Exaltation", "The sign where a planet is traditionally at its best.",
            "Uccha. Each Graha has one sign of exaltation, with a degree of deepest exaltation.",
            (f"{', '.join(exalted)} {'is' if len(exalted) == 1 else 'are'} exalted in your chart." if exalted else "No planet is exalted in your chart."), "planets"),
        row("Debilitation", "The sign where a planet is traditionally least comfortable. One factor, never a verdict.",
            "Neecha. The sign opposite a Graha's exaltation. Tradition describes conditions that can offset it, which this application does not yet evaluate.",
            (f"{', '.join(debil)} {'is' if len(debil) == 1 else 'are'} debilitated in your chart." if debil else "No planet is debilitated in your chart."), "planets"),
        row("Retrograde", "A planet that appeared to move backward in the sky at your birth.",
            "Vakri. Read as turning a Graha's results inward, delaying them or making them unconventional. Rahu and Ketu always move backward.",
            (f"{', '.join(retro)} {'was' if len(retro) == 1 else 'were'} retrograde at your birth." if retro else "No planet from Mars to Saturn was retrograde at your birth."), "planets"),
        row("Combustion", "A planet so close to the Sun that it is read as outshone.",
            "Asta. A Graha within a set distance of the Sun is considered weakened in what it signifies.",
            (f"{', '.join(combust)} {'is' if len(combust) == 1 else 'are'} combust in your chart." if combust else "No planet is combust in your chart."), "planets"),
        row("Yoga", "A named combination of planets that tradition links with a particular result.",
            "A yoga forms only when every one of its conditions is met, and other factors can strengthen or reduce it.",
            (f"The rules here find {len(yogas)} in your chart. {', '.join(yogas)}." if yogas else "The rules here find none of their yogas in your chart."), "areas"),
        row("Mahadasha", "A major planetary period of your life, lasting between 6 and 20 years.",
            "The first level of Vimshottari Dasha. The sequence starts from the lord of the Janma Nakshatra.",
            (f"You are in the {run['mahadasha']['lord']} Mahadasha until {R.day(run['mahadasha']['end'])}." if run else "No period is running for the date shown."), "dasha"),
        row("Antardasha", "A sub period inside a Mahadasha, lasting months to a few years.",
            "The second level, also called Bhukti. Each Mahadasha holds nine, in the same planetary order, starting with its own lord.",
            (f"You are in the {run['antardasha']['lord']} Antardasha until {R.day(run['antardasha']['end'])}." if run else "No period is running for the date shown."), "dasha"),
        row("Pratyantardasha", "A shorter slice inside an Antardasha, lasting weeks to months.",
            "The third level. Nine in each Antardasha, in the same proportion.",
            (f"You are in the {run['pratyantardasha']['lord']} Pratyantardasha until {R.day(run['pratyantardasha']['end'])}." if run and run.get("pratyantardasha") else "Shown on the Dasha tab."), "dasha"),
        row("Varga", "A divisional chart. A closer view of one area of life, made by dividing each sign into parts.",
            f"Each Varga maps a fraction of a sign to another sign. {len(VARGAS)} are calculated here, from D1 to D60.",
            f"In your Dasamsa, the chart read for career, the Lagna is {RASHIS[bundle['vargas']['10']['placements']['Lagna'] - 1][0]}.", "kundli"),
        row("Navamsa", "The ninth divisional chart. Read beside the birth chart for marriage and for each planet's inner strength.",
            "D9. Each sign is divided into nine parts of 3 degrees 20 minutes. A Graha in the same sign in D1 and D9 is Vargottama.",
            f"Your Navamsa Lagna is {RASHIS[nav['Lagna'] - 1][0]}.", "kundli"),
        row("Ayanamsha", "The correction that turns the Western, season based zodiac into the star based zodiac Jyotisha uses.",
            "The angular difference between the tropical and sidereal zodiacs. It is why a Vedic sign is often one sign earlier than a Western one.",
            f"Your chart uses the {rec['config']['ayanamsha'].capitalize()} ayanamsha, {rec['ayanamsha_dms']} at your birth.", "settings"),
        row("Rahu and Ketu", "Two calculated points where the Moon's path crosses the Sun's. They are not physical bodies.",
            "The lunar nodes, always exactly opposite each other. Rahu is read as appetite and ambition, Ketu as detachment.",
            f"Your Rahu is in {p['Rahu']['sign']} in the {_ord(p['Rahu']['house'])} house and Ketu is in {p['Ketu']['sign']} in the {_ord(p['Ketu']['house'])} house.", "planets"),
    ]


# ---------------------------------------------------------------- yoga audit

def _modifiers(c: dict, names) -> list[str]:
    out, lagna_lord = [], c["lagna"]["lord"]
    for n in names:
        e = c["planets"][n]
        if e["dignity"]["status"] == "debilitated":
            out.append(f"{n} is debilitated")
        if e.get("combust", {}).get("is_combust"):
            out.append(f"{n} is combust")
        if e["house"] in DUSTHANAS:
            out.append(f"{n} is placed in the {_ord(e['house'])} house, a house of difficulty")
        bad = [h for h in e.get("owns_houses", ()) if h in DUSTHANAS]
        if bad and n != lagna_lord:
            out.append(f"{n} also rules the {' and '.join(_ord(h) for h in bad)} house")
    return out


def yoga_audit(bundle: dict) -> list[dict]:
    """Every yoga rule in the engine, with each condition marked, its modifiers and a classification.

    Established under the selected rule   every condition of the rule as written here is met. Reducing factors are listed beside it
    Partially met                         some conditions are met, or the rule is met in a form on which authorities differ
    Not established                       no condition is met
    Not evaluated                         the application has no rule for it yet

    Established says the stated rule holds. It does not say the classical result follows.

    The engine's own rule decides whether a yoga is present. This audit never adds one.
    """
    c = bundle["analysis"]
    p = c["planets"]
    fired = {r["rule_id"]: r for r in bundle["rules"]}
    out = []

    def add(rule, conditions, involved, mods, disputed=None, extra=None, met=None, alt=False):
        met = all(ok for _, ok in conditions) if met is None else met
        assert met == (rule.rule_id in fired), f"audit and engine disagree on {rule.rule_id}"
        some = any(ok for _, ok in conditions)
        status = (ESTABLISHED if met and not disputed else PARTIAL if (met and disputed) or (some and len(conditions) > 1 and not alt) else NOT_ESTABLISHED)
        out.append({"rule_id": rule.rule_id, "name": rule.name, "status": status, "rule": rule.condition_text,
                    "traditional_result": rule.result_text, "planets": involved, "kind": "named yoga" if rule.rule_id.startswith("YOGA_") else "placement strength",
                    "functional_role": [f"{n} is {c['planets'][n]['functional']['label']} for this Lagna" for n in involved if n in c["planets"] and c["planets"][n].get("functional")],
                    "conditions": [{"text": t, "met": bool(ok), "label": ("Form present" if ok else "Form absent") if alt else ("Met" if ok else "Not met")} for t, ok in conditions],
                    "any_one_suffices": alt, "deciding": (disputed if met and disputed else next((t for t, ok in conditions if not ok), "") if not met else ""), "modifiers": mods,
                    "disputed": disputed or "", "chart_facts": (fired.get(rule.rule_id) or {}).get("chart_facts", extra or ""),
                    "source": f"{rule.rule_id}. {SOURCE_NOTE}"})

    moon_house = p["Moon"]["house"]
    for rule in RULES:
        rid = rule.rule_id
        if rid == "YOGA_GAJAKESARI":
            n = (p["Jupiter"]["house"] - moon_house) % 12 + 1
            add(rule, [(f"Jupiter is in the 1st, 4th, 7th or 10th house counted from the Moon. It is in the {_ord(n)}", n in (1, 4, 7, 10))],
                ["Jupiter", "Moon"], _modifiers(c, ["Jupiter", "Moon"]) if n in (1, 4, 7, 10) else [])
        elif rid == "YOGA_BUDHADITYA":
            same = p["Sun"]["sign_number"] == p["Mercury"]["sign_number"]
            add(rule, [(f"Sun and Mercury are in the same sign. Sun is in {p['Sun']['sign']}, Mercury in {p['Mercury']['sign']}", same)],
                ["Sun", "Mercury"], _modifiers(c, ["Sun", "Mercury"]) if same else [])
        elif rid == "YOGA_CHANDRA_MANGALA":
            same = p["Moon"]["sign_number"] == p["Mars"]["sign_number"]
            add(rule, [(f"Moon and Mars are in the same sign. Moon is in {p['Moon']['sign']}, Mars in {p['Mars']['sign']}", same)],
                ["Moon", "Mars"], _modifiers(c, ["Moon", "Mars"]) if same else [])
        elif rid in ("YOGA_RUCHAKA", "YOGA_BHADRA", "YOGA_HAMSA", "YOGA_MALAVYA", "YOGA_SHASHA"):
            planet = {"YOGA_RUCHAKA": "Mars", "YOGA_BHADRA": "Mercury", "YOGA_HAMSA": "Jupiter", "YOGA_MALAVYA": "Venus", "YOGA_SHASHA": "Saturn"}[rid]
            e = p[planet]
            strong = e["dignity"]["status"] in ("own sign", "exalted", "moolatrikona")
            kendra = e["house"] in KENDRAS
            from_moon = (e["house"] - moon_house) % 12 + 1 in (1, 4, 7, 10)
            note = (f"{planet} is strong by sign and is in a kendra counted from the Moon, though not from the Lagna. Some traditions accept this. This application counts from the Lagna only."
                    if strong and from_moon and not kendra else "")
            add(rule, [(f"{planet} is in its own, Moolatrikona or exaltation sign. It is in {e['sign']}, {e['dignity']['status']}", strong),
                       (f"{planet} is in the 1st, 4th, 7th or 10th house from the Lagna. It is in the {_ord(e['house'])}", kendra)],
                [planet], _modifiers(c, [planet]) if strong and kendra else [], extra=note)
        elif rid == "YOGA_VIPARITA_RAJA":
            cond, lords = [], []
            for h, form in ((6, "Harsha"), (8, "Sarala"), (12, "Vimala")):
                lord = _lord_of(c, h)
                ok = p[lord]["house"] in DUSTHANAS
                cond.append((f"{form}. The {_ord(h)} lord {lord} is in the 6th, 8th or 12th house. It is in the {_ord(p[lord]['house'])}", ok))
                if ok:
                    lords.append(lord)
            met = bool(lords)
            disputed = ("The planet involved is also the Lagna lord. Tradition reads a Lagna lord in a house of difficulty as a strain, so authorities differ on whether the yoga gives its result."
                        if any(lord == c["lagna"]["lord"] for lord in lords) else None)
            mods = [f"{lord} shares its sign with {', '.join(p[lord]['conjunct'])}, which many authorities read as diluting the yoga" for lord in lords if p[lord].get("conjunct")]
            mods += [m for m in _modifiers(c, lords) if "debilitated" in m or "combust" in m]
            add(rule, cond, list(dict.fromkeys(lords)), mods if met else [], disputed if met else None, met=met, alt=True,
                extra="One form out of three is enough under the rule selected here. Stricter readings also ask that the planet be free of other influence.")
        elif rid == "YOGA_PARIVARTANA":
            ex = c["exchanges"]
            mods = []
            for x in ex:
                ha, hb = x["houses"]
                if ha in DUSTHANAS or hb in DUSTHANAS:
                    mods.append(f"The exchange of {x['planets'][0]} and {x['planets'][1]} involves a house of difficulty, the Dainya type, read as mixed")
                elif 3 in (ha, hb):
                    mods.append(f"The exchange of {x['planets'][0]} and {x['planets'][1]} involves the 3rd house, the Khala type, read as variable")
            add(rule, [("Two planets each sit in a sign ruled by the other" + (". " + "; ".join(f"{x['planets'][0]} and {x['planets'][1]}" for x in ex) if ex else ". No such pair exists"), bool(ex))],
                sorted({n for x in ex for n in x["planets"]}), mods)
        elif rid == "LAGNA_LORD_STRONG":
            e = p[c["lagna"]["lord"]]
            add(rule, [(f"The Lagna lord {e['name']} is in a kendra or trikona. It is in the {_ord(e['house'])} house", e["house"] in KENDRAS + TRIKONAS),
                       (f"It is not debilitated or in an enemy's sign. It is in {e['sign']}, {e['dignity']['status']}", e["dignity"]["strength"] >= 0)],
                [e["name"]], [m for m in _modifiers(c, [e["name"]]) if "combust" in m])
        elif rid in ("YOGA_RAJA", "YOGA_DHANA"):
            hit = fired.get(rid)
            facts = hit["chart_facts"] if hit else ""
            main, _, weak = facts.partition(" Weakening factors. ")
            mods = [w.strip().rstrip(".") for w in weak.replace("Tradition reads these as reducing the result.", "").split(". ") if w.strip().rstrip(".")]
            involved = [n for n in PLANETS if n in main]
            add(rule, [(rule.condition_text.rstrip(".") + (". " + main.rstrip(".") if main else ". No qualifying pair is linked in this chart"), bool(hit))], involved, mods)
    weak = [n for n in PLANETS if p[n]["dignity"]["status"] == "debilitated"]
    out.append({"rule_id": "NEECHA_BHANGA", "name": "Neecha Bhanga, cancellation of debilitation", "status": NOT_EVALUATED, "kind": "cancellation rule",
                "rule": "Several conditions under which tradition treats a debilitated planet's weakness as cancelled.", "traditional_result": "",
                "planets": weak, "functional_role": [], "conditions": [], "any_one_suffices": False, "deciding": "", "modifiers": [], "disputed": "",
                "chart_facts": (f"{', '.join(weak)} {'is' if len(weak) == 1 else 'are'} debilitated in this chart, so the question arises here and is left open." if weak
                                else "No planet is debilitated in this chart, so the question does not arise."),
                "source": "NEECHA_BHANGA. No rule is implemented. Authorities list differing conditions and none has been verified for this application."})
    return out


def yoga_summary(audit: list[dict]) -> dict:
    order = [ESTABLISHED, PARTIAL, NOT_ESTABLISHED, NOT_EVALUATED]
    return {k: [y["name"] for y in audit if y["status"] == k] for k in order}
