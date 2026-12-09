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
from . import reading as R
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
    "health": dict(label="Health and vitality", houses=(1,), support=(6, 8), karakas=("Sun", "Moon"), varga=1,
                   words=("health", "vitality", "illness", "disease", "sick", "energy", "body", "fitness")),
    "wealth": dict(label="Wealth and finances", houses=(2, 11), support=(5, 9), karakas=("Jupiter", "Venus"), varga=2,
                   words=("wealth", "money", "financ", "income", "rich", "savings", "earn", "salary", "invest", "stock", "lottery")),
    "career": dict(label="Career and profession", houses=(10,), support=(6, 2, 11), karakas=("Sun", "Saturn", "Mercury", "Jupiter"), varga=10,
                   words=("career", "job", "profession", "work", "promotion", "business", "employment", "boss", "office")),
    "higher_education": dict(label="Advanced studies", houses=(9,), support=(5,), karakas=("Jupiter",), varga=24,
                             words=("advanced stud", "higher stud", "higher education", "further stud", "masters", "master s", "phd", "doctorate", "postgrad", "research", "graduate school", "specialis", "specializ")),
    "education": dict(label="Education and learning", houses=(4, 5), support=(9, 2), karakas=("Mercury", "Jupiter"), varga=24,
                      words=("education", "study", "studies", "exam", "college", "university", "degree", "learning", "school")),
    "fortune": dict(label="Fortune and luck", houses=(9,), support=(5, 11), karakas=("Jupiter",), varga=9,
                    words=("fortune", "luck", "opportunit", "destiny", "bhagya")),
    "courage": dict(label="Effort, courage and siblings", houses=(3,), support=(11,), karakas=("Mars",), varga=3,
                    words=("sibling", "brother", "sister", "courage", "initiative", "effort", "hard work", "confidence")),
    "love": dict(label="Love and relationships", houses=(5,), support=(7, 11), karakas=("Venus",), varga=9,
                 words=("love", "relationship", "romance", "romantic", "dating", "girlfriend", "boyfriend", "crush")),
    "marriage": dict(label="Marriage, husband or wife", houses=(7,), support=(2, 4), karakas=("Venus", "Jupiter"), varga=9,
                     words=("marriage", "marry", "marri", "spouse", "husband", "wife", "wedding", "partner")),
    "friends": dict(label="Friendship and gains", houses=(11,), support=(3,), karakas=("Jupiter",), varga=1,
                    words=("friend", "network", "social", "gains")),
    "parents": dict(label="Parents and family", houses=(9, 4), support=(), karakas=("Sun", "Moon"), varga=12,
                    words=("parent", "father", "mother", "ancest", "family")),
    "children": dict(label="Children", houses=(5,), support=(9,), karakas=("Jupiter",), varga=7,
                     words=("child", "children", "kids", "son", "daughter", "progeny", "pregnan")),
    "home": dict(label="Home, property and comforts", houses=(4,), support=(2, 11), karakas=("Moon", "Mars", "Venus"), varga=4,
                 words=("home", "house", "property", "land", "vehicle", "car", "comfort", "real estate")),
    "obstacles": dict(label="Struggles and resilience", houses=(6, 8, 12), support=(), karakas=("Saturn",), varga=30,
                      words=("obstacle", "delay", "struggle", "difficult", "problem", "enemy", "debt", "setback", "recover", "hardship")),
    "foreign": dict(label="Foreign travel and settlement", houses=(12, 9), support=(7,), karakas=("Rahu",), varga=1,
                    words=("foreign", "abroad", "travel", "overseas", "settle", "visa", "immigra", "relocat")),
    "spirituality": dict(label="Spirituality and inner life", houses=(9, 12), support=(5,), karakas=("Jupiter", "Ketu"), varga=20,
                         words=("spiritual", "moksha", "meditation", "dharma", "religion", "inner", "god", "temple")),
}

HOUSE_PLAIN = R.HOUSE_PLAIN
SIGN_TRAITS = {
    "Mesha": "energetic, direct and independent", "Vrishabha": "steady, practical and fond of comfort",
    "Mithuna": "talkative, curious and quick witted", "Karka": "caring, home loving and emotionally sensitive",
    "Simha": "confident, proud and generous", "Kanya": "careful, analytical and helpful",
    "Tula": "charming, fair minded and sociable", "Vrishchika": "intense, private and determined",
    "Dhanu": "principled, optimistic and fond of learning or travel", "Makara": "disciplined, responsible and career minded",
    "Kumbha": "independent, thoughtful and unconventional", "Meena": "gentle, imaginative and compassionate",
}
PARTNER_BY_PLANET = {
    "Sun": "a proud, self assured partner with a strong sense of dignity", "Moon": "a caring, emotional partner whose moods can change",
    "Mars": "an energetic, assertive partner, with tradition advising patience to avoid friction",
    "Mercury": "a youthful, talkative and intelligent partner", "Jupiter": "a wise, educated, good natured partner with strong values",
    "Venus": "an attractive, affectionate partner who values comfort and beauty",
    "Saturn": "a mature, serious, hard working partner, with marriage tending to come later rather than early",
    "Rahu": "an unconventional partner, possibly from a different background or culture",
    "Ketu": "a quiet, inward or spiritually inclined partner, with closeness needing effort",
}
WORK_BY_PLANET = {
    "Sun": "leadership, administration and government", "Moon": "public facing work, care, food and hospitality",
    "Mars": "engineering, technical work, defence, sports and surgery", "Mercury": "commerce, writing, analysis, software and communication",
    "Jupiter": "teaching, advising, law and finance", "Venus": "arts, design, entertainment and luxury goods",
    "Saturn": "structured organisations, manufacturing, research and long term service",
    "Rahu": "technology, foreign connections and unconventional fields", "Ketu": "research, specialised technical work and spiritual fields",
}
RATING = {"Strong traditional support": "Favourable", "Moderate traditional support": "Fairly favourable",
          "Mixed indications": "Mixed", "Limited traditional support": "Needs more effort", "Insufficient evidence": "Unclear"}
_LEVEL = {"Strong traditional support": 0, "Moderate traditional support": 1, "Mixed indications": 2, "Limited traditional support": 3}

# What each rating traditionally means in everyday life. Four levels per area. Favourable, fairly favourable, mixed, needs more effort.
MEANING = {
    "career": ("Work tends to go well. Tradition expects recognition, responsibility and steady progress when effort is applied.",
               "Work goes reasonably well. Progress comes, with some stretches where you have to push or wait.",
               "Work brings both wins and frustrations. Good stretches alternate with stalls, so timing and persistence matter.",
               "Career tends to take longer to settle. Tradition expects more changes, slower recognition and a need to prove yourself."),
    "marriage": ("Tradition expects a supportive partner and a stable married life.",
                 "Tradition expects a good marriage overall, with some adjustment or patience needed along the way.",
                 "Married life brings both closeness and friction. Tradition would stress choosing carefully and communicating well.",
                 "Tradition expects marriage to come later or to need more work, with compromise and patience playing a large part."),
    "wealth": ("Money tends to come and to stay. Tradition expects steady income and the ability to save.",
               "Finances are sound overall, with some uneven stretches.",
               "Money comes in but also goes out. Tradition expects income with matching expenses, so planning matters.",
               "Building savings takes discipline. Tradition expects slower accumulation or irregular income."),
    "health": ("Tradition expects sturdy energy and good recovery.",
               "Energy is generally good, with some periods needing more rest and care.",
               "Energy goes up and down. Tradition would advise a regular routine and not ignoring small problems.",
               "Tradition would advise extra attention to routine, rest and regular check ups. This says nothing about any specific illness."),
    "education": ("Learning comes easily. Tradition expects strong studies and good results from effort.",
                  "Studies go well overall, with some subjects or periods needing extra effort.",
                  "Studies bring a mix of strong results and interruptions or distractions.",
                  "Formal study takes more effort or follows an unusual path. Tradition expects breaks, changes of direction, or learning that comes more through experience."),
    "children": ("Tradition expects happiness through children and a close bond.",
                 "Tradition expects happiness through children, with some patience needed.",
                 "Tradition expects both joy and worry around children.",
                 "Tradition expects matters of children to need patience, or to come later than hoped."),
    "home": ("Tradition expects a comfortable home and good prospects for property and vehicles.",
             "Home life is comfortable overall, with property coming through steady effort.",
             "Home and property bring both comfort and upheaval, such as moves or repairs.",
             "Tradition expects settling down to take time, with moves or delays around property."),
    "parents": ("Tradition expects support and goodwill from parents and elders.",
                "Tradition expects a supportive family, with some distance or differences at times.",
                "Relations with parents bring both support and strain.",
                "Tradition expects some distance, differences or added responsibility around parents."),
    "courage": ("Tradition expects drive, self confidence and helpful siblings.",
                "Initiative is good, with support from siblings in most matters.",
                "Bursts of drive alternate with hesitation, and relations with siblings run warm and cool.",
                "Tradition expects self starting to take effort, or some distance from siblings."),
    "spirituality": ("Tradition expects a natural pull toward faith, reflection or the study of deeper subjects.",
                     "An interest in inner life is present and tends to grow with age.",
                     "The pull toward inner life comes and goes with circumstances.",
                     "Tradition expects spiritual interest to develop late or to come through difficulty."),
    "foreign": ("Tradition expects travel abroad or links with foreign places to come readily.",
                "Foreign travel or connections are likely at some stage.",
                "Foreign opportunities appear but with hurdles such as delays or returns.",
                "Tradition sees life as centred closer to home, with foreign moves needing extra effort."),
    "fortune": ("Tradition expects timely help, good mentors and things falling into place.",
                "Luck is on your side more often than not.",
                "Luck runs in streaks, good and bad.",
                "Tradition expects results to come from your own effort more than from luck."),
    "friends": ("Tradition expects a wide circle, helpful friends and gains through contacts.",
                "Friends are supportive and gains through contacts are likely.",
                "Friendships and gains are uneven, with a few reliable people among many.",
                "Tradition expects a small circle and gains that come slowly."),
    "love": ("Tradition expects warm, happy relationships and affection that is returned.",
             "Relationships are generally happy, with some ups and downs along the way.",
             "Love brings both joy and heartache. Tradition would advise going slowly and being clear about expectations.",
             "Tradition expects matters of the heart to take patience, with relationships that start late or need work."),
    "higher_education": ("Tradition expects success in advanced study, research or specialised training.",
                         "Higher study goes well, with steady effort needed to finish.",
                         "Advanced study brings progress with interruptions, such as a change of subject or a gap.",
                         "Tradition expects higher study to take extra persistence, or to be gained later or outside the usual route."),
    "obstacles": ("Tradition expects you to handle setbacks well and come out ahead of rivals.",
                  "Setbacks are manageable and are usually overcome with effort.",
                  "Setbacks come regularly, and so does the ability to recover.",
                  "Tradition expects obstacles to test your patience, with slow but real recovery."),
}


def meaning(key: str, cat: str) -> str:
    if cat not in _LEVEL:
        return "The chart does not give enough clear signs to describe this area either way."
    return MEANING[key][_LEVEL[cat]]


PLAIN_DIGNITY = {
    "exalted": "at its strongest (exalted)", "moolatrikona": "in a sign of special strength", "own sign": "in its own sign, where it is strong",
    "friend's sign": "in a friendly sign", "neutral sign": "in a neutral sign", "enemy's sign": "in an unfriendly sign",
    "debilitated": "at its weakest (debilitated)", "not assigned": "not rated for strength",
}
PLAIN_CATEGORY = {
    "Strong traditional support": "Overall, tradition would read this chart as favourable for {x}.",
    "Moderate traditional support": "Overall, tradition would read this chart as fairly favourable for {x}, with a few things to work through.",
    "Mixed indications": "Overall, the chart gives a mixed picture for {x}. The good signs and the difficult signs are about equal.",
    "Limited traditional support": "Overall, tradition would read {x} as an area that takes more effort and patience in this chart.",
    "Insufficient evidence": "The chart does not give enough clear signs either way for {x}.",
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


GOOD_INFLUENCE = {"Jupiter": "Good advice, goodwill and steady growth", "Venus": "Comfort, charm and supportive relationships",
                  "Mercury": "Skill, clear thinking and good communication", "Moon": "Emotional support and public goodwill"}
HARD_INFLUENCE = {"Saturn": "delays and extra responsibility, with rewards that come late through steady effort", "Mars": "impatience, haste or conflict",
                  "Sun": "ego clashes or friction with people in authority", "Rahu": "restlessness and sudden, unconventional turns",
                  "Ketu": "detachment or loss of interest at times", "Moon": "changing moods and unsettled feelings", "Mercury": "overthinking or miscommunication"}
PUSH_INFLUENCE = {"Saturn": "Persistence and patience", "Mars": "Drive and competitive energy", "Sun": "Confidence and authority", "Rahu": "Ambition",
                  "Ketu": "Sharp focus", "Moon": "Sensitivity to what people need", "Mercury": "Resourcefulness"}


def _life(text: str, principle: str, polarity: str) -> str:
    """What a factor means in everyday life. Chosen by the kind of factor and the planet involved."""
    m = re.search(r"(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu)", text.replace("The significator", "").replace(" lord ", " ~ ", 1) if principle.startswith(("A natural", "Malefics", "The aspect")) else "")
    planet = m.group(1) if m else ""
    karaka = text.startswith("The significator")
    if principle.startswith(("A natural benefic", "The aspect of a natural benefic")):
        return f"{GOOD_INFLUENCE.get(planet, 'Helpful influences')} work in your favour here."
    if principle.startswith("Malefics in the 3rd"):
        return f"{PUSH_INFLUENCE.get(planet, 'Determination')} helps you get results here."
    if principle.startswith(("A natural malefic", "The aspect of Saturn or Mars")):
        return f"Watch for {HARD_INFLUENCE.get(planet, 'pressure')}."
    if principle.startswith("A planet in exaltation"):
        return "The natural strengths behind this area are well developed in you." if karaka else "You have natural ability in this area."
    if principle.startswith("A debilitated planet"):
        return "The natural strengths behind this area need conscious effort to build." if karaka else "Confidence in this area has to be built over time."
    if principle.startswith("A planet close to the Sun"):
        return "Your efforts here can be overshadowed or go unnoticed at times."
    if principle.startswith("Kendras and trikonas"):
        return "The wider conditions around this area are on your side." if karaka else "This area has solid backing in your chart, so effort here tends to pay off."
    if principle.startswith("The 6th, 8th and 12th"):
        return "The wider conditions around this area bring some strain." if karaka else "Progress here tends to come after obstacles or delay."
    if principle.startswith("Strength repeated"):
        return "The promise here is deep rooted and dependable."
    if principle.startswith("Weakness in the relevant"):
        return "Results here can fall short of first impressions unless you follow through."
    if " is present." in text:
        name = text.split(" is present.")[0]
        return f"A special combination in your chart ({name}) {'adds support to' if polarity == 'supporting' else 'adds strain to' if polarity == 'opposing' else 'is linked to'} this area."
    return ""


def _distinct(items: list[dict], n: int) -> list[str]:
    out = []
    for x in items:
        if x["life"] and x["life"] not in out:
            out.append(x["life"])
    return out[:n]


class _Factors:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, polarity: str, text: str, principle: str, plain: str = "") -> None:
        self.items.append({"id": f"E{len(self.items) + 1}", "polarity": polarity, "text": text, "principle": principle,
                           "plain": plain or text, "life": _life(text, principle, polarity)})

    def of(self, polarity: str) -> list[dict]:
        return [f for f in self.items if f["polarity"] == polarity]


def _harsh(o: str) -> str:
    if o == "Moon":
        return "The Moon, which was waning at birth and so counts as a strained influence,"
    if o == "Mercury":
        return "Mercury, which counts as strained here because it sits with a harsh planet,"
    return f"{o}, a planet tradition considers harsh,"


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


def _judge_planet(f: _Factors, c: dict, name: str, role: str, target_house: Optional[int] = None,
                  plain_role: str = "a key planet for this area") -> None:
    e = c["planets"][name]
    h, st = e["house"], e["dignity"]["strength"]
    if name in PLANETS:
        if st >= 2:
            f.add("supporting", f"{role} {name} is {e['dignity']['status']} in {e['sign']}.", "A planet in exaltation, Moolatrikona or its own sign gives its results with strength.",
                  f"{name}, {plain_role}, is in a sign where it is strong.")
        elif st == -3:
            f.add("opposing", f"{role} {name} is debilitated in {e['sign']}.", "A debilitated planet is traditionally read as giving its results with difficulty.",
                  f"{name}, {plain_role}, is in the sign where it is weakest.")
        if e.get("combust", {}).get("is_combust"):
            f.add("opposing", f"{role} {name} is combust, {e['combust']['separation']:.1f} degrees from the Sun.", "A planet close to the Sun is traditionally read as weakened.",
                  f"{name}, {plain_role}, is very close to the Sun, which tradition reads as weakening it.")
    if h in KENDRAS or h in TRIKONAS:
        f.add("supporting", f"{role} {name} sits in the {_ordinal(h)} house, a {'kendra' if h in KENDRAS else 'trikona'}.", "Kendras and trikonas are the strong, supportive houses.",
              f"{name}, {plain_role}, sits in one of the strong positions of the chart.")
    elif h in DUSTHANAS and target_house not in DUSTHANAS:
        f.add("opposing", f"{role} {name} sits in the {_ordinal(h)} house, a dusthana.", "The 6th, 8th and 12th houses are traditionally read as places of strain.",
              f"{name}, {plain_role}, sits in a position tradition links with obstacles and delay.")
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
                f.add("supporting", f"Natural benefic {o} occupies the {_ordinal(h)} house.", "A natural benefic in a house supports its affairs.",
                      f"{o}, a planet tradition considers helpful, sits in the part of the chart for {HOUSE_PLAIN[h]}.")
            elif h in UPACHAYAS:
                f.add("supporting", f"Natural malefic {o} occupies the {_ordinal(h)} house, an upachaya house.", "Malefics in the 3rd, 6th, 10th and 11th houses are traditionally read as productive.",
                      f"{o}, a tough planet, sits in the part of the chart for {HOUSE_PLAIN[h]}, where tradition says tough planets push for results.")
            else:
                f.add("opposing", f"Natural malefic {o} occupies the {_ordinal(h)} house.", "A natural malefic in a house is traditionally read as pressure on its affairs.",
                      f"{_harsh(o)} sits in the part of the chart for {HOUSE_PLAIN[h]} and puts pressure on it.")
        for p in hs["aspected_by"]:
            if p in c["benefics"]:
                f.add("supporting", f"{p} aspects the {_ordinal(h)} house.", "The aspect of a natural benefic supports a house.",
                      f"{p}, a helpful planet, looks onto the part of the chart for {HOUSE_PLAIN[h]} and protects it.")
            elif p in ("Saturn", "Mars"):
                f.add("opposing", f"{p} aspects the {_ordinal(h)} house.", "The aspect of Saturn or Mars is traditionally read as pressure or delay.",
                      f"{p} looks onto the part of the chart for {HOUSE_PLAIN[h]}, which tradition reads as {'delay and extra responsibility' if p == 'Saturn' else 'heat and friction'}.")
        _judge_planet(f, c, lord, f"The {_ordinal(h)} lord", h, f"the planet in charge of {HOUSE_PLAIN[h]}")
        if a["varga"] != 1 and lord in PLANETS:
            n = a["varga"]
            vs = bundle["vargas"][str(n)]["placements"][lord] - 1
            vd = dignity_in_sign(lord, vs)
            if n == 2:
                f.add("neutral", f"In the Hora chart (D2) the {_ordinal(h)} lord {lord} is in the {'Sun' if vs == 4 else 'Moon'}'s Hora.", "The Hora chart divides planets between the Sun's and the Moon's halves.")
            elif vd["strength"] >= 2:
                f.add("supporting", f"In the {VARGAS[n][0]} chart (D{n}) the {_ordinal(h)} lord {lord} is {vd['status']} in {RASHIS[vs][0]}.", "Strength repeated in the relevant divisional chart confirms the indication.",
                      f"In the finer chart used for this subject (the {VARGAS[n][0]}), {lord} is strong as well, which confirms the good sign.")
            elif vd["strength"] == -3:
                f.add("opposing", f"In the {VARGAS[n][0]} chart (D{n}) the {_ordinal(h)} lord {lord} is debilitated in {RASHIS[vs][0]}.", "Weakness in the relevant divisional chart tempers the indication.",
                      f"In the finer chart used for this subject (the {VARGAS[n][0]}), {lord} is weak, which tempers the picture.")
            else:
                f.add("neutral", f"In the {VARGAS[n][0]} chart (D{n}) the {_ordinal(h)} lord {lord} is in {RASHIS[vs][0]}, {vd['status']}.", "The relevant divisional chart refines the Rashi chart.")

    lords = {c["houses"][str(h)]["lord"] for h in a["houses"]}
    for k in a["karakas"]:
        if k not in lords:
            _judge_planet(f, c, k, "The significator", None, f"the natural planet of {SIGNIFIES[k].split(',')[0].replace('the ', '')}")

    rules = [r for r in bundle["rules"] if key in r["areas"] or (key == "general" and "general" in r["areas"])]
    for r in rules:
        f.add(r["polarity"], f"{r['name']} is present. {r['chart_facts']}", r["traditional_result"],
              f"The chart has a named combination called {r['name']}. {r['traditional_result']}")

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
            "rules": rules, "timing": timing, "relevant_planets": sorted(relevant), "varga": a["varga"], "active_now": active}


def _why_relevant(c: dict, key: str, planet: str) -> str:
    a = AREAS[key]
    reasons = []
    for h in a["houses"]:
        hs = c["houses"][str(h)]
        if hs["lord"] == planet:
            reasons.append(f"is in charge of {HOUSE_PLAIN[h]}")
        if planet in hs["occupants"]:
            reasons.append(f"sits in the part of the chart for {HOUSE_PLAIN[h]}")
    if planet in a["karakas"]:
        reasons.append(f"is the natural planet for {a['label'].lower()}")
    return " and ".join(reasons)


def timing_windows(bundle: dict, relevant: set, min_age: float, max_age: float, now: datetime) -> list[dict]:
    """Antardasha periods ruled by a planet tied to the area, inside an age range. Ages are counted from birth."""
    d = bundle["dasha"]
    birth = datetime.fromisoformat(d["birth"])
    rows = []
    for md in d["mahadashas"]:
        for ad in md["antardashas"]:
            s, e = datetime.fromisoformat(ad["start"]), datetime.fromisoformat(ad["end"])
            age_s, age_e = (s - birth).days / 365.25, (e - birth).days / 365.25
            if age_e <= min_age or age_s >= max_age or e <= birth or ad["lord"] not in relevant:
                continue
            both = md["lord"] in relevant
            rows.append({"mahadasha": md["lord"], "antardasha": ad["lord"], "start": ad["start"], "end": ad["end"],
                         "age_from": round(max(age_s, 0.0), 1), "age_to": round(age_e, 1),
                         "strength": "Stronger" if both else "Possible",
                         "status": "past" if e <= now else "now" if s <= now else "ahead"})
    return rows


def _technical_summary(label: str, r: dict) -> str:
    s, o = r["supporting"], r["opposing"]
    out = f"{len(s)} supporting and {len(o)} opposing factors were found, which gives the category {r['category']}."
    if s:
        out += f" Clearest support. {s[0]['text']}"
    if o:
        out += f" Clearest strain. {o[0]['text']}"
    return out


def _age_range(q: str, default: tuple, age_now: float) -> tuple:
    m = re.search(r"between (\d{2}) and (\d{2})", q) or re.search(r"(\d{2}) to (\d{2})", q)
    if m and 14 <= int(m.group(1)) < int(m.group(2)) <= 90:
        return float(m.group(1)), float(m.group(2))
    m = re.search(r"after (?:age )?(\d{2})\b", q)
    if m and 14 <= int(m.group(1)) <= 85:
        return float(m.group(1)), float(m.group(1)) + 15
    lo, hi = default
    if age_now > hi - 2:                       # the usual range is already behind this person
        lo, hi = age_now, age_now + 12
    return float(lo), float(hi)


def _area_answer(bundle: dict, key: str, depth: str, focus: str, now, q: str = "") -> dict:
    r = area_reading(bundle, key, now)
    c, label = bundle["analysis"], r["label"]
    birth = datetime.fromisoformat(bundle["dasha"]["birth"])
    age_now = (now - birth).days / 365.25
    relevant = set(r["relevant_planets"])
    wants_when = bool(re.search(r" when |window|timing| age |what age|how soon|how long|which year|what year| time ", q)) or focus == "when"
    wants_kind = bool(re.search(r"what type|what kind|which type|which kind|what sort|nature of|describe|personality|what will my|how will my|look like|which field|what field|which career|what career|suited", q))

    plain = []
    direct = PLAIN_CATEGORY[r["category"]].format(x=label.lower()) + (" In everyday terms. " + meaning(key, r["category"]) if r["category"] in _LEVEL else "")
    if r["category"] != "Insufficient evidence":
        if r["supporting"]:
            plain.append({"heading": "What helps", "points": _distinct(r["supporting"], 4)})
        if r["opposing"]:
            plain.append({"heading": "What to watch", "points": _distinct(r["opposing"], 4)})

    # Timing, in plain words, always for marriage and whenever asked.
    windows = []
    if wants_when or key == "marriage":
        default = (21, 40) if key == "marriage" else (age_now, age_now + 10)
        lo, hi = _age_range(q, default, age_now)
        windows = timing_windows(bundle, relevant, lo, hi, now)
        who = [f"{p} ({_why_relevant(c, key, p)})" for p in sorted(relevant) if _why_relevant(c, key, p)]
        pts = [f"Tradition does not name a date. It looks for the planetary periods (Dasha) ruled by the planets tied to {label.lower()} in the chart. Here those are {'; '.join(who)}."]
        strong = [w for w in windows if w["strength"] == "Stronger" and w["status"] != "past"]
        possible = [w for w in windows if w["strength"] == "Possible" and w["status"] != "past"]
        if strong:
            w = strong[0]
            pts.append(f"The strongest window between ages {lo:g} and {hi:g} is from {_date(w['start'])} to {_date(w['end'])}, around age {w['age_from']:g} to {w['age_to']:g}. Both the main period ({w['mahadasha']}) and the sub period ({w['antardasha']}) belong to those planets."
                       + (f" {len(strong) - 1} more strong window{'s' if len(strong) > 2 else ''} follow{'s' if len(strong) == 2 else ''} and are listed in the table." if len(strong) > 1 else ""))
        if possible:
            w = possible[0]
            pts.append(f"{'A lighter' if strong else 'The first'} window is from {_date(w['start'])} to {_date(w['end'])}, around age {w['age_from']:g} to {w['age_to']:g}, when the sub period belongs to {w['antardasha']}."
                       + (" No window in this age range has both the main and the sub period ruled by these planets, so tradition would call these possible rather than strong." if not strong else ""))
        past = [w for w in windows if w["status"] == "past"]
        if past:
            pts.append(f"{len(past)} earlier window{'s' if len(past) > 1 else ''} in this age range {'have' if len(past) > 1 else 'has'} already passed. The table lists {'them' if len(past) > 1 else 'it'}.")
        if not strong and not possible:
            pts.append(f"No period between ages {lo:g} and {hi:g} is ruled by those planets. Tradition would not single out a window in that range from the Dasha alone.")
        pts.append("These are periods when tradition expects the subject to come to the fore. They are not a prediction that an event will happen, and personal choice and circumstance decide the rest.")
        plain.insert(0, {"heading": "When" if key != "marriage" else "When, and at what age", "points": pts})

    if wants_kind and key == "marriage":
        h7 = c["houses"]["7"]
        pts = [f"The marriage part of this chart falls in the sign {h7['sign']}. Tradition describes a partner shown by this sign as {SIGN_TRAITS[h7['sign']]}."]
        for o in h7["occupants"]:
            pts.append(f"{o} sits in that part of the chart, which tradition reads as {PARTNER_BY_PLANET[o]}.")
        lord = h7["lord"]
        le = c["planets"][lord]
        pts.append(f"The planet in charge of marriage here is {lord}. It is {PLAIN_DIGNITY[le['dignity']['status']]}, which tradition reads as {'a capable, well placed partner' if le['dignity']['strength'] >= 2 else 'a partner who faces some struggles of their own' if le['dignity']['strength'] <= -1 else 'an ordinary, balanced picture'}.")
        pts.append("These are general traditional descriptions drawn from the sign and planets involved. They describe a type, not a specific person, and apply the same way to a husband or a wife.")
        plain.insert(1 if windows or wants_when else 0, {"heading": "What kind of partner", "points": pts})
    elif wants_kind and key == "career":
        h10 = c["houses"]["10"]
        pts = [f"The planet in charge of career in this chart is {h10['lord']}. Tradition links it with {WORK_BY_PLANET[h10['lord']]}."]
        for o in h10["occupants"]:
            pts.append(f"{o} sits in the career part of the chart, adding {WORK_BY_PLANET[o]}.")
        pts.append("These are broad traditional associations, not career advice. Interests, training and opportunity matter far more.")
        plain.insert(0, {"heading": "What kind of work", "points": pts})
    elif wants_kind:
        plain.insert(0, {"heading": "What kind", "points": ["The rule library has no verified descriptions for this part of the question, so it is left unanswered rather than guessed."]})
    if key == "fortune":
        lb = R.luck_block(bundle, meaning("fortune", r["category"]))
        plain.insert(0, {"heading": lb["heading"], "points": lb["points"][1:]})

    if not (wants_when or key == "marriage"):
        plain.append({"heading": "Timing", "points": [_when_active(bundle, r, now)]})

    sections = []

    def items(fs, with_principle):
        return [f"{x['text']} {('Principle. ' + x['principle']) if with_principle else ''}".strip() for x in fs]

    wp = depth in ("expert", "teach")
    if focus == "rules":
        sections.append({"title": "Rules applied", "items": [f"{x['name']}. Condition. {x['condition']} Chart facts. {x['chart_facts']} Status. {x['verification_status']}. {x['source_note']}" for x in r["rules"]] or ["No named yoga in the library applies to this area in this chart."]})
        sections.append({"title": "General principles used", "items": sorted({x["principle"] for x in r["factors"]})})
        sections.append({"title": "How the category is decided", "items": [CATEGORY_RULE]})
    else:
        if focus == "against":
            sections.append({"title": "What argues against a favourable reading", "items": items(r["opposing"], True) or ["No opposing factor was found for this area."]})
        sections.append({"title": "Technical summary", "items": [_technical_summary(label, r)]})
        sections.append({"title": "Chart evidence", "items": items([x for x in r["factors"] if x["polarity"] == "neutral"], wp)})
        sections.append({"title": "Supporting factors", "items": items(r["supporting"], wp) or ["None found."]})
        if focus != "against":
            sections.append({"title": "Contradictory factors", "items": items(r["opposing"], wp) or ["None found."]})
        sections.append({"title": "Dasha timing", "items": r["timing"]})
        n = r["varga"]
        if n != 1 and depth != "simple":
            v = bundle["vargas"][str(n)]
            sections.append({"title": f"Relevant divisional chart, {v['name']} (D{n})", "items": [v["method"]] + ([v["birth_time_warning"]] if "birth_time_warning" in v else [])})
        if depth != "simple":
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

    if focus == "against":
        plain = [{"heading": "What could work against it", "points": _distinct(r["opposing"], 8) or ["Nothing in the rule library counts against this area in the chart."]}] + [p for p in plain if p["heading"] != "What to watch"]
        n_op = len(_distinct(r["opposing"], 8))
        direct = (f"{n_op} thing{'s' if n_op != 1 else ''} in your chart count{'' if n_op != 1 else 's'} against {label.lower()}. {'They are' if n_op != 1 else 'It is'} listed first, followed by what helps."
                  if n_op else f"Nothing in the rule library counts against {label.lower()} in your chart.")
    if focus == "rules":
        named = [f"{x['name']}. {R.YOGA_PLAIN.get(x['rule_id'], x['traditional_result'])} In your chart. {x['chart_facts']}" for x in r["rules"]]
        basis = [f"The reading weighs {len(r['supporting'])} sign{'s' if len(r['supporting']) != 1 else ''} in favour against {len(r['opposing'])} that count against. That balance gives the rating {RATING.get(r['category'], r['category'])}."]
        plain = [{"heading": "What this reading is based on", "points": basis + (named or ["No named combination applies to this area in your chart. The reading rests on where the planets tied to this area sit and how strong they are."])
                  + ["These are commonly taught traditional rules. None has yet been checked against a classical text by a reviewer, so no verse is quoted."]}] + plain
        direct = f"Here is what the reading of {label.lower()} rests on. The overall rating stays {str(RATING.get(r['category'], r['category'])).lower()}."

    limits = list(LIMITS)
    if key == "health":
        limits.insert(0, "This is not medical advice and no condition is being diagnosed. For any health concern, see a qualified medical professional.")
    if key == "wealth":
        limits.insert(0, "This is not financial or investment advice.")
    follow = {"marriage": ["What kind of partner?", "When is the marriage window?"], "career": ["What kind of work suits me?", "When is career most active?"]}.get(key, ["When is this area active?"])
    return {
        "topic": key, "title": label, "support_category": r["category"], "rating": RATING[r["category"]], "direct_answer": direct,
        "plain_answer": plain, "windows": windows,
        "sections": sections, "evidence": r["factors"], "rules": r["rules"], "limitations": limits,
        "suggested_followups": follow + ["What argues against this?", "Which rules support this?"],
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
    plain = [{"heading": f"What {name} stands for", "points": [f"{name} stands for {R.STANDS_FOR[name]}."]},
             {"heading": "How strong it is in your chart", "points": [R.strength_sentence(e),
                 f"It sits in the part of your chart for {R.HOUSE_PLAIN[e['house']]}, so its influence is felt most there."]}]
    if name in PLANETS:
        plain.append({"heading": "Is it helpful for you", "points": [
            f"{name} is {e['functional']['label']} for your rising sign. It is in charge of {R.houses_plain(e['owns_houses'])}.",
            R.TONE_TEXT[R.tone(e)].replace("this to be a", "its periods to be").replace("a mixed period", "its periods to be mixed").replace("a more demanding period that asks", "its periods to be more demanding and to ask").replace("period,", "periods,")]})
    else:
        plain.append({"heading": "Is it helpful for you", "points": [e["functional"]["reason"]]})
    if e["conjunct"]:
        plain.append({"heading": "Planets with it", "points": [f"{name} shares its sign with {', '.join(e['conjunct'])}. Tradition reads planets together as blending what they stand for."]})
    when = []
    for md in bundle["dasha"]["mahadashas"]:
        if md["lord"] == name and md["end"] > bundle["dasha"]["birth"]:
            when.append(f"The {name} main period runs from {R.day(md['start'])} to {R.day(md['end'])}, from about age {R.age_at(bundle, md['start']):g} to {R.age_at(bundle, md['end']):g}.")
    if nxt:
        when.append(f"The next {name} sub period runs from {R.day(nxt[0]['start'])} to {R.day(nxt[0]['end'])}, around age {R.age_at(bundle, nxt[0]['start']):g}.")
    if run and name in (run["mahadasha"]["lord"], run["antardasha"]["lord"]):
        when.insert(0, f"{name} is active right now as a period lord.")
    plain.append({"heading": "When it is most active", "points": when or [f"No {name} period falls in the calculated cycle ahead."]})
    summary = f"{name} stands for {R.STANDS_FOR[name]}. In your chart, {R.strength_sentence(e)}"
    return {"topic": f"planet:{name}", "title": f"{name} in your chart", "support_category": None, "direct_answer": summary, "plain_answer": plain,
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
    plain = [R.period_block(bundle, now),
             {"heading": "What comes next", "points": [
                 f"{R.day(u['start'])} to {R.day(u['end'])} (age {R.age_at(bundle, u['start']):g} to {R.age_at(bundle, u['end']):g}). {u['mahadasha']} main period, {u['antardasha']} sub period. The focus turns to {R.themes(c, u['antardasha'])}. {R.TONE_TEXT[R.tone(c['planets'][u['antardasha']])]}"
                 for u in nxt[:5]]},
             {"heading": "How periods work", "points": [
                 f"Your life is divided into planetary periods that add up to 120 years. Your birth star, {d['birth_nakshatra']}, set the first one. Each main period has nine sub periods.",
                 "A period brings forward what its planet stands for and the parts of life that planet is in charge of in your chart."]}]
    plain = [plain[0], plain[2]]
    return {"topic": "dasha", "title": "Your Dasha periods", "support_category": None, "plain_answer": plain,
            "tables": dasha_tables(bundle, now) + [outlook_table(bundle, now, 5.0)],
            "direct_answer": f"You are in the {run['mahadasha']['lord']} main period and the {run['antardasha']['lord']} sub period. Here is what tradition expects from them.",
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
    if first:
        direct = f"Here is how tradition would read the next {years:g} years, period by period. It shows which parts of life come into focus and when. It is a map of timing, not a forecast of events."
    return {"topic": "outlook", "title": f"Your next {years:g} years", "support_category": None, "direct_answer": direct,
            "plain_answer": R.outlook_blocks(bundle, now, years)[1:],
            "tables": [outlook_table(bundle, now, years)],
            "sections": sections, "evidence": [], "rules": [], "limitations": LIMITS,
            "suggested_followups": ["Tell me about my career", "What is my current Dasha?", "What are my yogas?"]}


def _yoga_answer(bundle: dict) -> dict:
    rs = [r for r in bundle["rules"] if r["kind"] == "yoga"]
    return {"topic": "yogas", "title": "Special combinations in your chart", "support_category": None, "plain_answer": [R.yoga_block(bundle)],
            "direct_answer": (f"Your chart has {len(rs)} of the {sum(1 for _ in _yoga_names())} special combinations this app checks for. Each one is explained below." if rs
                              else f"None of the {sum(1 for _ in _yoga_names())} special combinations this app checks for is fully formed in your chart. That is common and is not a bad sign."),
            "sections": [{"title": r["name"], "items": [f"Condition. {r['condition']}", f"In this chart. {r['chart_facts']}", f"Traditional reading. {r['traditional_result']}", f"Source status. {r['verification_status']}. {r['source_note']}"]} for r in rs]
            + [{"title": "Note", "items": ["A yoga is declared only when every required condition is satisfied. The library is small and does not cover every classical yoga."]}],
            "tables": ([{"title": "Why each one applies to your chart",
                         "columns": ["Combination", "What it needs", "What your chart has"],
                         "rows": [[r["name"], r["condition"], r["chart_facts"]] for r in rs],
                         "note": "Each combination is listed only when every condition in the middle column is met. These are commonly taught rules. They have not yet been checked against a classical text by a reviewer."}] if rs else []),
            "evidence": [], "rules": rs, "limitations": LIMITS, "suggested_followups": ["Tell me about my career", "What is my current Dasha?"]}


def _yoga_names():
    from .rules import RULES
    return [r for r in RULES if r.kind == "yoga"]


def _when_active(bundle: dict, r: dict, now: datetime) -> str:
    birth = datetime.fromisoformat(bundle["dasha"]["birth"])
    age_now = (now - birth).days / 365.25
    run = running(bundle["dasha"], now)
    rel = set(r["relevant_planets"])
    if run and (run["mahadasha"]["lord"] in rel or run["antardasha"]["lord"] in rel):
        which = "main period" if run["mahadasha"]["lord"] in rel else "sub period"
        until = run["mahadasha"]["end"] if run["mahadasha"]["lord"] in rel else run["antardasha"]["end"]
        return f"In focus now, through your current {which}, until {_date(until)}."
    ahead = [w for w in timing_windows(bundle, set(r["relevant_planets"]), age_now, age_now + 15, now) if w["status"] == "ahead"]
    if ahead:
        w = ahead[0]
        return f"Comes into focus next from {_date(w['start'])} to {_date(w['end'])}, around age {w['age_from']:g} to {w['age_to']:g}."
    return "No period in the next 15 years puts this area in special focus."


def positions_table(bundle: dict) -> dict:
    rec = bundle["record"]
    rows = [["Lagna (rising sign)", rec["lagna"]["rashi"], rec["lagna"]["degrees_in_rashi_dms"], rec["lagna"]["nakshatra"], str(rec["lagna"]["pada"]), "1", R.HOUSE_PLAIN[1].capitalize()]]
    for n, g in rec["grahas"].items():
        retro = " (R)" if g.get("retrograde") and n not in ("Rahu", "Ketu") else ""
        rows.append([n + retro, g["rashi"], g["degrees_in_rashi_dms"], g["nakshatra"], str(g["pada"]), str(g["house"]), R.HOUSE_PLAIN[g["house"]].capitalize()])
    return {"title": "Planetary positions", "columns": ["Planet", "Sign", "Degree", "Birth star", "Quarter", "House", "Area of life"], "rows": rows,
            "note": "(R) marks a retrograde planet. House is counted from the rising sign."}


def dasha_tables(bundle: dict, now: datetime) -> list[dict]:
    d = bundle["dasha"]
    run = running(d, now)
    main = []
    for md in d["mahadashas"]:
        if md["end"] <= d["birth"]:
            continue
        is_now = bool(run and run["mahadasha"]["start"] == md["start"])
        main.append([md["lord"], _date(max(md["start"], d["birth"])), _date(md["end"]), f"{R.age_at(bundle, md['start']):g} to {R.age_at(bundle, md['end']):g}", "Now" if is_now else ""])
    out = [{"title": "Main periods (Mahadasha)", "columns": ["Planet", "From", "To", "Age", ""], "rows": main,
            "note": "Each main period is ruled by one planet. Dates are calculated boundaries, not events."}]
    if run:
        cur = next(m for m in d["mahadashas"] if m["start"] == run["mahadasha"]["start"])
        sub = [[ad["lord"], _date(ad["start"]), _date(ad["end"]), f"{R.age_at(bundle, ad['start']):g} to {R.age_at(bundle, ad['end']):g}",
                "Now" if ad["start"] == run["antardasha"]["start"] else ""] for ad in cur["antardashas"]]
        out.append({"title": f"Sub periods (Antardasha) inside the current {cur['lord']} main period", "columns": ["Planet", "From", "To", "Age", ""], "rows": sub, "note": ""})
        cur_ad = next(a for a in cur["antardashas"] if a["start"] == run["antardasha"]["start"])
        fine = [[pd["lord"], _date(pd["start"]), _date(pd["end"]), "Now" if pd["start"] == run["pratyantardasha"]["start"] else ""] for pd in cur_ad["pratyantardashas"]]
        out.append({"title": f"Sub sub periods (Pratyantardasha) inside the current {cur['lord']} / {cur_ad['lord']} sub period", "columns": ["Planet", "From", "To", ""], "rows": fine, "note": ""})
    return out


def outlook_table(bundle: dict, now: datetime, years: float) -> dict:
    c = bundle["analysis"]
    rows = []
    for u in upcoming(bundle["dasha"], now, years):
        e = c["planets"][u["antardasha"]]
        rows.append([f"{u['mahadasha']} / {u['antardasha']}", "Now" if u["is_current"] else _date(u["start"]), _date(u["end"]),
                     f"{R.age_at(bundle, u['start']):g} to {R.age_at(bundle, u['end']):g}", R.themes(c, u["antardasha"]).capitalize(), R.tone(e).capitalize()])
    return {"title": f"The next {years:g} years, period by period", "columns": ["Main / sub period", "From", "To", "Age", "What comes into focus", "Expected tone"],
            "rows": rows, "note": "Supportive means tradition expects effort to be rewarded. Demanding means it expects patience to be needed. Mixed is in between."}


def _overview_answer(bundle: dict, now) -> dict:
    c = bundle["analysis"]
    rec = bundle["record"]["birth_identity"]
    technical, themes, best, hard = [], [], [], []
    for key, a in AREAS.items():
        r = area_reading(bundle, key, now)
        rating = RATING[r["category"]]
        pts = [meaning(key, r["category"])]
        if r["category"] in _LEVEL:
            if r["supporting"]:
                pts.append("What helps. " + " ".join(_distinct(r["supporting"], 3)))
            if r["opposing"]:
                pts.append("What to watch. " + " ".join(_distinct(r["opposing"], 3)))
        pts.append("Timing. " + _when_active(bundle, r, now))
        themes.append({"heading": f"{r['label']} ({rating})", "points": pts})
        technical.append(f"{r['label']}. {r['category']} ({len(r['supporting'])} supporting, {len(r['opposing'])} opposing factors).")
        if rating == "Favourable":
            best.append(r["label"].lower())
        elif rating == "Needs more effort":
            hard.append(r["label"].lower())
    run = running(bundle["dasha"], now)
    glance = {"heading": "You at a glance", "points": [
        f"Your rising sign (Lagna) is {rec['lagna']}. Your Moon sign (Rashi) is {rec['janma_rashi']}. Your birth star (Nakshatra) is {rec['janma_nakshatra']}, quarter {rec['nakshatra_pada']}."]
        + ([f"You are in the {run['mahadasha']['lord']} main period until {_date(run['mahadasha']['end'])}, and in its {run['antardasha']['lord']} sub period until {_date(run['antardasha']['end'])}."] if run else [])}
    direct = "Here is how tradition would read each part of your life from your chart."
    if best:
        direct += f" The brightest areas are {', '.join(best[:4])}."
    if hard:
        direct += f" The areas asking for the most patience are {', '.join(hard[:4])}."
    return {"topic": "overview", "title": "Your full reading", "support_category": None,
            "direct_answer": direct,
            "plain_answer": [glance] + themes + [R.yoga_block(bundle)],
            "tables": [positions_table(bundle)] + dasha_tables(bundle, now)[:2],
            "sections": [{"title": "Chart basics", "items": [f"Lagna is {c['lagna']['sign']} with lord {c['lagna']['lord']}. {_planet_line(c, c['lagna']['lord'])}. The Moon is in its {c['moon']['paksha']} phase."]},
                         {"title": "Factor counts behind each rating", "items": technical},
                         {"title": "How the rating is decided", "items": [CATEGORY_RULE, "A rating counts the traditional factors for and against. It does not weigh them the way an experienced astrologer would."]}],
            "evidence": [], "rules": bundle["rules"], "limitations": LIMITS,
            "suggested_followups": ["Tell me about my health", "How is my wealth and finances?", "Tell me about love and relationships", "What does the next five years look like?"]}


def _planets_answer(bundle: dict) -> dict:
    c = bundle["analysis"]
    p = c["planets"]
    strong = [n for n in PLANETS if p[n]["dignity"]["strength"] >= 2]
    fav = [n for n in PLANETS if p[n]["functional"]["label"] in ("favourable", "most favourable")]
    weak = [n for n in PLANETS if p[n]["dignity"]["status"] == "debilitated"]
    direct = (f"Strong by sign. {', '.join(strong) if strong else 'none'}. Weakest by sign (debilitated). {', '.join(weak) if weak else 'none'}. "
              f"Helpful for your rising sign. {', '.join(fav) if fav else 'none'}. Details for every planet follow.")
    return {"topic": "planets", "title": "Your planets, strong and weak, helpful and challenging", "support_category": None,
            "direct_answer": direct, "plain_answer": R.planet_blocks(bundle), "tables": [positions_table(bundle)],
            "sections": [], "evidence": [], "rules": [], "limitations": LIMITS,
            "suggested_followups": ["What are my yogas?", "What is my current period?", "Give me my full reading"]}


def _fallback(reason: str = "") -> dict:
    return {"topic": "unknown", "title": "I could not match that question", "support_category": "Insufficient evidence",
            "direct_answer": (reason + " " if reason else "") + INSUFFICIENT,
            "sections": [{"title": "What I can answer", "items": [
                "A life area. Career, marriage, wealth, health, education, children, home, parents, siblings, spirituality, foreign travel, fortune, friends, obstacles.",
                "A planet. For example, why does Saturn matter in my chart.",
                "Timing. My current Dasha, or what the next five years look like.",
                "Which planets are strong, weak, helpful or challenging for you.",
                "Special combinations (yogas) in the chart, your luck and fortune, or your full reading."]}],
            "evidence": [], "rules": [], "limitations": LIMITS,
            "suggested_followups": ["Give me my full reading", "Tell me about my career", "Show my Dasha periods", "What does the next five years look like?"]}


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
        # The area with the most matching keywords wins. Ties go to the earlier area.
        scores = {k: sum(1 for w in a["words"] if re.search(rf" {re.escape(w)}", q)) for k, a in AREAS.items()}
        area = max(scores, key=lambda k: scores[k]) if max(scores.values()) > 0 else None
        focus = "against" if re.search(r"against|contradict|weak|negative|downside|what could go wrong", q) else \
                "rules" if re.search(r"which rule|what rule|rules|source|classical|how did you|why do you say|evidence", q) else "all"
        if re.search(r"teach|learning jyotisha|as if i am learning|explain the principle", q):
            depth = "teach"
        if re.search(r"simple|simply|in short|briefly", q):
            depth = "simple"
        wants_time = re.search(r" when |timing| active |window", q)
        if wants_time and focus == "all":
            focus = "when"
        if re.search(r"planetary positions?|planet positions?|positions? of (the |my )?planets|where are my planets", q):
            ans = _planets_answer(bundle)
            ans.update({"title": "Your planetary positions", "direct_answer": "Here is where each planet stood at your birth.", "plain_answer": []})
        elif re.search(r"which planets?|favou?rable planets?|planets? (are|is) (good|bad|strong|weak|favou?rable|helpful)|exalted|debilitated|strong planets?|weak planets?|benefic|malefic|all (my )?planets|my planets", q) and not planet:
            ans = _planets_answer(bundle)
        elif re.search(r"overview|summary|overall|general outlook|everything|whole chart|full reading|my reading|about me|about my chart|my horoscope|my kundli", q) and not area:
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
            ans = _area_answer(bundle, area, depth, focus, now, q)
        elif planet:
            ans = _planet_answer(bundle, planet, depth, now)
        elif re.search(r"dasha|dasa|mahadasha|antardasha|sudasha|period|bhukti|running", q):
            ans = _dasha_answer(bundle, now)
        elif context_topic in AREAS and (focus != "all" or wants_time or depth == "teach" or re.search(r" why | more | explain | detail|what kind|what type|which field|suit| this | that | it |elaborate|go on|continue", q)):
            ans = _area_answer(bundle, context_topic, "expert" if re.search(r" more | detail", q) else depth, focus, now, q)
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
