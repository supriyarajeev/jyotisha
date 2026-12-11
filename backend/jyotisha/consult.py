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
from .vargas import TIME_SENSITIVE, VARGAS
from . import taxonomy as T
from . import synthesis
from . import sources
from .zodiac import RASHIS

INSUFFICIENT = "I do not have sufficient verified chart evidence or classical source support to make that conclusion."
GENERATED_BY = "Worked out by fixed rules from your chart. No birth data left this server."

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

# Question words for each area. Labels, definitions, houses and order come from taxonomy.py, the one canonical list.
AREA_WORDS = {
    "health": ("health", "vitality", "illness", "disease", "sick", "energy", "body", "fitness"),
    "wealth": ("wealth", "money", "financ", "income", "rich", "savings", "earn", "salary", "invest", "stock", "lottery"),
    "career": ("career", "job", "profession", "work", "promotion", "business", "employment", "boss", "office"),
    "education": ("education", "study", "studies", "exam", "college", "university", "degree", "learning", "school", "advanced stud", "higher stud", "higher education", "further stud", "masters", "master s", "phd", "doctorate", "postgrad", "research", "graduate school", "specialis", "specializ", "research", "intelligen", "knowledge"),
    "fortune": ("fortune", "luck", "opportunit", "destiny", "bhagya"),
    "courage": ("sibling", "brother", "sister", "courage", "initiative", "effort", "hard work", "confidence"),
    "love": ("love", "relationship", "romance", "romantic", "dating", "girlfriend", "boyfriend", "crush"),
    "marriage": ("marriage", "marry", "marri", "spouse", "husband", "wife", "wedding", "partner"),
    "friends": ("friend", "network", "social", "gains", "communit", "supporter"),
    "parents": ("parent", "father", "mother", "ancest", "family"),
    "children": ("child", "children", "kids", "son", "daughter", "progeny", "pregnan"),
    "home": ("home", "house", "property", "land", "vehicle", "car", "comfort", "real estate"),
    "obstacles": ("obstacle", "delay", "struggle", "difficult", "problem", "enemy", "debt", "setback", "recover", "hardship", "challenge", "dispute", "competition", "litigation"),
    "foreign": ("foreign", "abroad", "travel", "overseas", "settle", "visa", "immigra", "relocat", "journey"),
    "spirituality": ("spiritual", "moksha", "meditation", "dharma", "religion", "inner", "god", "temple"),
}
AREAS = {}
for _id, _key, _label, _defn, _houses, _support, _karakas, _varga in T.LIFE_AREAS:
    if _key != T.TIMING_KEY:
        AREAS[_key] = dict(id=_id, label=_label, definition=_defn, houses=_houses, support=_support, karakas=_karakas, varga=_varga, words=AREA_WORDS[_key])
TIMING_WORDS = ("life phase", "phases of", "turning point", "timing of my life", "major periods", "what is coming", "transitions")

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
    "Mars": "an energetic, assertive partner, and it helps to bring patience to avoid friction",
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
# Assessment labels summarise the balance of factors found. They are not probabilities and not forecasts.
RATING = {"Strong traditional support": "Strong supporting indications", "Moderate traditional support": "Supporting indications",
          "Mixed indications": "Mixed indications", "Limited traditional support": "Notable challenges or qualifications",
          "Insufficient evidence": "Insufficient evidence for a firm assessment"}
_LEVEL = {"Strong traditional support": 0, "Moderate traditional support": 1, "Mixed indications": 2, "Limited traditional support": 3}

# What each rating traditionally means in everyday life. Four levels per area. Favourable, fairly favourable, mixed, needs more effort.
MEANING = {   # the takeaway for each area at each of the four levels. Emphasis and tendency, never a fixed outcome
    "career": ("Your chart is well set up for work. Recognition and responsibility tend to follow steady effort.",
               "Work is on a sound footing, with some stretches where you have to push or wait.",
               "Work can bring both wins and frustrations. Good stretches may alternate with stalls, so timing and persistence matter.",
               "Career may take longer to settle, with more changes along the way and recognition that builds slowly."),
    "marriage": ("Partnership is one of the better supported parts of your chart, with a steady and supportive bond indicated.",
                 "Marriage is supported overall, with some adjustment needed along the way.",
                 "Married life can hold both closeness and friction. Choosing carefully and talking things through matter here.",
                 "Marriage may come later or ask for more work, with compromise playing a large part."),
    "wealth": ("Money matters are well supported. Income tends to be steady and saving comes more easily.",
               "Finances are sound overall, with some uneven stretches.",
               "Money can come in and go out in equal measure, so planning makes a real difference.",
               "Building savings can take discipline, with slower accumulation or uneven income."),
    "health": ("Your constitution is well supported, with good energy and recovery indicated.",
               "Energy is generally good, with some periods that call for more rest and care.",
               "Energy can go up and down. A regular routine helps, and small problems are better not ignored.",
               "Routine, rest and regular check ups deserve extra attention. This says nothing about any specific illness."),
    "education": ("Learning is a strength in your chart, and study tends to reward the effort you put in.",
                  "Studies are supported overall, with some subjects or periods needing extra effort.",
                  "Study can bring a mix of strong results and interruptions or distractions.",
                  "Formal study may take more effort or follow an unusual path, with learning that comes through experience as much as through classrooms."),
    "children": ("Matters of children are well supported, with a close bond indicated.",
                 "Happiness through children is indicated, with some patience needed.",
                 "Children can bring both joy and worry.",
                 "Matters of children may need patience, or come later than hoped."),
    "home": ("Home life is well supported, with good prospects for property and comfort.",
             "Home life is comfortable overall, with property coming through steady effort.",
             "Home and property can bring both comfort and upheaval, such as moves or repairs.",
             "Settling down may take time, with moves or delays around property."),
    "parents": ("Family is a source of support in your chart, with goodwill from parents and elders indicated.",
                "Your family is supportive on the whole, with some distance or differences at times.",
                "Relations with parents can hold both support and strain, each real in its own way.",
                "There may be some distance, differences or added responsibility around parents."),
    "courage": ("Initiative comes naturally, and siblings are likely to be a help.",
                "Initiative is good, with support from siblings in most matters.",
                "Bursts of drive may alternate with hesitation, and relations with siblings can run warm and cool.",
                "Starting things on your own may take effort, and there can be some distance from siblings."),
    "spirituality": ("A natural pull towards faith, reflection or deeper study is indicated.",
                     "An interest in inner life is present and tends to grow with age.",
                     "The pull towards inner life may come and go with circumstances.",
                     "Interest in inner life may develop late, or arrive through difficult experiences."),
    "foreign": ("Travel and links with places far from home are likely to come readily.",
                "Foreign travel or connections are likely at some stage.",
                "Foreign opportunities can appear but with hurdles such as delays or returns.",
                "Life is more likely to be centred closer to home, with moves abroad needing extra effort."),
    "fortune": ("Help tends to arrive when it is needed, through mentors and well timed openings.",
                "Luck is on your side more often than not.",
                "Luck can run in streaks, good and bad.",
                "Results are more likely to come from your own effort than from luck."),
    "friends": ("A wide and helpful circle is indicated, with gains through the people you know.",
                "Friends are supportive and gains through contacts are likely.",
                "Friendships and gains can be uneven, with a few reliable people among many.",
                "A smaller circle is indicated, with gains that build slowly."),
    "love": ("Warm relationships and returned affection are well supported in your chart.",
             "Relationships are generally happy, with some ups and downs along the way.",
             "Love can bring both joy and heartache. Going slowly and being clear about expectations tends to help.",
             "Matters of the heart may take patience, with relationships that start late or need work."),
    "obstacles": ("You are well equipped to handle setbacks and to come out ahead of rivals.",
                  "Setbacks are manageable and are usually overcome with effort.",
                  "Setbacks may come regularly, and so does the ability to recover.",
                  "Obstacles can test your patience, with recovery that is slow but real."),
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
    "Strong traditional support": "Overall, your chart shows supportive influences for {x}.",
    "Moderate traditional support": "Overall, your chart is supportive for {x}, with a few points that qualify it.",
    "Mixed indications": "Overall, the chart gives a mixed picture for {x}. The good signs and the difficult signs are about equal.",
    "Limited traditional support": "Overall, your chart shows more demanding influences for {x}, so this area can take more effort.",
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


CATEGORY_RULE = ("The label is decided by weighing, not counting. The lord of the area's house comes first, read by its placement and its own condition together. "
                 "Influences on the house come next, then the natural significator, then the divisional chart and any audited yoga as confirmation or qualification. "
                 "When the main factors disagree the label is Mixed. Cancellation rules such as Neecha Bhanga are not applied, because their conditions are not evaluated. No score is produced.")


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

    def add(self, polarity: str, text: str, principle: str, plain: str = "", life: Optional[str] = None) -> None:
        self.items.append({"id": f"E{len(self.items) + 1}", "polarity": polarity, "text": text, "principle": principle,
                           "plain": plain or text, "life": _life(text, principle, polarity) if life is None else life})

    def of(self, polarity: str) -> list[dict]:
        return [f for f in self.items if f["polarity"] == polarity]


def _harsh(o: str) -> str:
    if o == "Moon":
        return "The Moon, which was waning at birth and so counts as a strained influence,"
    if o == "Mercury":
        return "Mercury, which counts as strained here because it sits with a harsh planet,"
    return f"{o}, a planet considered harsh,"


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
    what = HOUSE_PLAIN[target_house] if target_house else SIGNIFIES[name].split(",")[0].replace("the ", "")
    if name in PLANETS:
        if st >= 2:
            f.add("supporting", f"{role} {name} is in {e['sign']}, {_a(e['dignity']['status'])}.", "A planet in exaltation, Moolatrikona or its own sign gives its results with strength.",
                  f"{name}, {plain_role}, is in a sign where it is strong.",
                  life=f"{name} acts at full strength there, so {what} is carried by a capable planet.")
        elif st == -3:
            f.add("opposing", f"{role} {name} is debilitated in {e['sign']}.", "A debilitated planet is read as giving its results with difficulty.",
                  f"{name}, {plain_role}, is in the sign where it is weakest.",
                  life=f"{name} works from its weakest sign, so {what} asks for more effort before it gives results.")
        if e.get("combust", {}).get("is_combust"):
            f.add("opposing", f"{role} {name} is combust, {e['combust']['separation']:.1f} degrees from the Sun.", "A planet close to the Sun is read as weakened.",
                  f"{name}, {plain_role}, is very close to the Sun, which weakens it.",
                  life=f"So close to the Sun, {name} is read as outshone, and what it does for {what} can go unnoticed.")
    if h in KENDRAS or h in TRIKONAS:
        kind = "kendra" if h in KENDRAS else "trikona"
        link = (f"This ties {what} to {HOUSE_PLAIN[h]} and puts its lord in one of the strong houses of the chart." if target_house and target_house != h
                else f"The lord stays in its own house, which is associated with that house looking after itself." if target_house
                else f"{name} holds one of the strong houses of the chart, in the area of {HOUSE_PLAIN[h]}.")
        f.add("supporting", f"{role} {name} sits in the {_ordinal(h)} house, a {kind}.", "Kendras and trikonas are the strong, supportive houses.",
              f"{name}, {plain_role}, sits in one of the strong positions of the chart.", life=link)
    elif h in DUSTHANAS and target_house not in DUSTHANAS:
        link = (f"This ties {what} to {HOUSE_PLAIN[h]}, a house of difficulty, so the chart points to results after obstacles or delay." if target_house
                else f"{name} sits in the area of {HOUSE_PLAIN[h]}, a house of difficulty, which puts some strain on {what}.")
        f.add("opposing", f"{role} {name} sits in the {_ordinal(h)} house, a dusthana.", "The 6th, 8th and 12th houses are read as places of strain.",
              f"{name}, {plain_role}, sits in a position associated with obstacles and delay.", life=link)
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
                      f"{o}, a planet considered helpful, sits in the part of the chart for {HOUSE_PLAIN[h]}.",
                      life=f"{GOOD_INFLUENCE.get(o, 'Helpful influences')} are read into {HOUSE_PLAIN[h]}.")
            elif h in UPACHAYAS:
                f.add("supporting", f"Natural malefic {o} occupies the {_ordinal(h)} house, an upachaya house.", "Malefics in the 3rd, 6th, 10th and 11th houses are read as productive.",
                      f"{o}, a tough planet, sits in the part of the chart for {HOUSE_PLAIN[h]}, where tough planets push for results.",
                      life=f"In a house that improves with time, {PUSH_INFLUENCE.get(o, 'determination').lower()} is read as working for {HOUSE_PLAIN[h]}.")
            else:
                f.add("opposing", f"Natural malefic {o} occupies the {_ordinal(h)} house.", "A natural malefic in a house is read as pressure on its affairs.",
                      f"{_harsh(o)} sits in the part of the chart for {HOUSE_PLAIN[h]} and puts pressure on it.",
                      life=f"This is associated with {HARD_INFLUENCE.get(o, 'pressure')} in matters of {HOUSE_PLAIN[h]}.")
        for p in hs["aspected_by"]:
            if p in c["benefics"]:
                f.add("supporting", f"{p} aspects the {_ordinal(h)} house.", "The aspect of a natural benefic supports a house.",
                      f"{p}, a helpful planet, looks onto the part of the chart for {HOUSE_PLAIN[h]} and protects it.",
                      life=f"From the {_ordinal(c['planets'][p]['house'])} house, {p} lends {GOOD_INFLUENCE.get(p, 'support').lower()} to {HOUSE_PLAIN[h]}.")
            elif p in ("Saturn", "Mars"):
                f.add("opposing", f"{p} aspects the {_ordinal(h)} house.", "The aspect of Saturn or Mars is read as pressure or delay.",
                      f"{p} looks onto the part of the chart for {HOUSE_PLAIN[h]}, which is associated with {'delay and extra responsibility' if p == 'Saturn' else 'heat and friction'}.",
                      life=f"From the {_ordinal(c['planets'][p]['house'])} house, {p} brings {'delay and added responsibility' if p == 'Saturn' else 'heat and friction'} to {HOUSE_PLAIN[h]}.")
        _judge_planet(f, c, lord, f"The {_ordinal(h)} lord", h, f"the planet in charge of {HOUSE_PLAIN[h]}")
        if a["varga"] != 1 and lord in PLANETS:
            n = a["varga"]
            vs = bundle["vargas"][str(n)]["placements"][lord] - 1
            vd = dignity_in_sign(lord, vs)
            if n == 2:
                f.add("neutral", f"In the Hora chart (D2) the {_ordinal(h)} lord {lord} is in the {'Sun' if vs == 4 else 'Moon'}'s Hora.", "The Hora chart divides planets between the Sun's and the Moon's halves.")
            elif vd["strength"] >= 2:
                f.add("supporting", f"In the {VARGAS[n][0]} chart (D{n}) the {_ordinal(h)} lord {lord} is in {RASHIS[vs][0]}, {_a(vd['status'])}.", "Strength repeated in the relevant divisional chart confirms the indication.",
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
              f"The chart has a named combination called {r['name']}. {r['traditional_result']}",
              life=R.YOGA_PLAIN.get(r["rule_id"], r["traditional_result"]))

    sup, opp = f.of("supporting"), f.of("opposing")
    # A yoga enters the reading only when the condition by condition audit establishes it. One that is partly met or disputed
    # is recorded as considered and is not relied on.
    from . import guide
    if "_yoga_status" not in bundle:
        bundle["_yoga_status"] = {y.get("rule_id"): y["status"] for y in guide.yoga_audit(bundle)}
    status = bundle["_yoga_status"]
    relied = [x for x in rules if status.get(x["rule_id"], guide.ESTABLISHED) == guide.ESTABLISHED]
    set_aside = [x for x in rules if x not in relied]
    syn = synthesis.read(bundle, a, key, relied)                # the label comes from weighing the main factors. The lists above stay as evidence
    syn["provenance"]["considered_not_relied_on"] = [f"{x['name']}. {status[x['rule_id']]}." for x in set_aside]
    cat = syn["category"]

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
            timing.append(f"Of these, {', '.join(active)} is connected to this area as a house lord, occupant or significator. A link through a significator alone is a secondary one and does not by itself make the area current.")
        else:
            timing.append("None of the running period lords is a house lord, occupant or significator for this area.")
    windows = [u for u in upcoming(bundle["dasha"], now, 5.0) if not u["is_current"] and (u["antardasha"] in relevant or u["mahadasha"] in relevant)]
    for u in windows[:4]:
        which = u["antardasha"] if u["antardasha"] in relevant else u["mahadasha"]
        timing.append(f"{u['mahadasha']} Mahadasha, {u['antardasha']} Antardasha runs from {_date(u['start'])} to {_date(u['end'])}. {which} is connected to this area.")
    if not windows:
        timing.append("No Antardasha in the next 5 years is ruled by a planet directly connected to this area.")

    return {"key": key, "label": a["label"], "factors": f.items, "supporting": sup, "opposing": opp, "category": cat,
            "rules": rules, "timing": timing, "relevant_planets": sorted(relevant), "varga": a["varga"], "active_now": active, "synthesis": syn}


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


def _english(text: str) -> str:
    """The reading keeps Sanskrit names of signs, stars and yogas. House classes are given in English."""
    return (text.replace("a kendra", "an angular house").replace("a trikona", "a trinal house").replace("a dusthana", "a house of difficulty")
            .replace("an upachaya house", "a house that improves with time"))


def _fact_points(items: list[dict], n: int) -> list[str]:
    """Each point is the fact in the chart, then what is read from it. Divisional chart facts have their own block."""
    out = []
    for x in items:
        if "chart (D" in x["text"]:
            continue
        t = _english((x["text"] + (" " + x["life"] if x["life"] else "")).strip())
        if t not in out:
            out.append(t)
    return out[:n]


def _condition(e: dict) -> str:
    bits = []
    if e.get("retrograde"):
        bits.append("retrograde")
    if e.get("combust", {}).get("is_combust"):
        bits.append("combust")
    if e.get("vargottama"):
        bits.append("Vargottama")
    return ", ".join(bits).capitalize() or "None"


def _in_your_chart(bundle: dict, key: str) -> list[str]:
    a, c, pts = AREAS[key], bundle["analysis"], []
    for h in a["houses"]:
        hs = c["houses"][str(h)]
        lord = hs["lord"]
        le = c["planets"][lord]
        line = (f"The {_ordinal(h)} house, which governs {HOUSE_MEANS[h]}, falls in {hs['sign']}. Its lord {lord} sits in the "
                f"{_ordinal(le['house'])} house in {le['sign']}, in {_a(le['dignity']['status'])}"
                + (f", and is {_condition(le).lower().replace('vargottama', 'Vargottama')}." if _condition(le) != "None" else "."))
        if hs["occupants"]:
            line += f" {_join(hs['occupants'])} {'occupies' if len(hs['occupants']) == 1 else 'occupy'} this house."
        else:
            line += " No planet occupies this house."
        if hs["aspected_by"]:
            line += f" It receives the aspect of {_join(hs['aspected_by'])}."
        pts.append(line)
    for k in a["karakas"]:
        ke = c["planets"][k]
        pts.append(f"{k}, the natural significator of {SIGNIFIES[k].split(',')[0].replace('the ', '')}, sits in the {_ordinal(ke['house'])} house in {ke['sign']}"
                   + (f", in {_a(ke['dignity']['status'])}" if k in PLANETS else "")
                   + (f", and is {_condition(ke).lower().replace('vargottama', 'Vargottama')}" if _condition(ke) != "None" else "") + ".")
    return pts


def _a(status: str) -> str:
    """Dignity as it reads after the word in. 'own sign' becomes 'its own sign', 'exalted' becomes 'its exaltation sign'."""
    return {"not assigned": "a sign where no dignity is assigned to the nodes", "exalted": "its exaltation sign", "debilitated": "its debilitation sign", "moolatrikona": "its Moolatrikona sign", "own sign": "its own sign",
            "friend's sign": "a friend's sign", "enemy's sign": "an enemy's sign", "neutral sign": "a neutral sign"}.get(status, status)


def _join(names: list[str]) -> str:
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _varga_points(bundle: dict, key: str, r: dict) -> list[str]:
    a, c, pts = AREAS[key], bundle["analysis"], []
    n = a["varga"]
    for x in r["factors"]:
        if "chart (D" in x["text"]:
            pts.append((x["text"] + (" " + x["life"] if x["life"] else "")).strip())
    lords = []
    for h in a["houses"]:
        lord = c["houses"][str(h)]["lord"]
        if lord not in lords:
            lords.append(lord)
    for lord in lords:
        le = c["planets"][lord]
        if n != 9:
            pts.append(f"In the Navamsa (D9), the chart used to confirm every planet's strength, {lord} is in {le['navamsa_sign']}, in {_a(le['navamsa_dignity']['status'])}"
                       + (". It holds the same sign in both charts, which is called Vargottama and is read as added strength." if le["vargottama"] else "."))
    if n == 1:
        pts.insert(0, "This area is judged from the Rāśi chart (D1) itself. No separate divisional chart is assigned to it in this framework.")
    else:
        v = bundle["vargas"][str(n)]
        pts.insert(0, f"The divisional chart for this area is the {v['name']} (D{n}), used for {v['area']}.")
        if "birth_time_warning" in v:
            pts.append(v["birth_time_warning"])
    return pts


NOW_LABEL = {"prominent": "Prominent now", "some": "Some influence now", "none": "Not especially emphasized now"}


def current_influence(bundle: dict, key: str, now: Optional[datetime] = None) -> dict:
    """Whether the running periods bring one life area into focus. Separate from what the chart says about the area overall.

    Only direct links count. A period lord must rule or occupy a house read for the area. The first house listed for an area is its own house
    and weighs most. The sub period (Antardasha) weighs more than the major period (Mahadasha), which is the background of many years.
    A planet that is only the natural significator of an area, or only aspects it, does not make the area current. The sub sub period,
    which lasts weeks, is not counted.

        own house through the sub period lord      3        own house through the major period lord     2
        another house through the sub period lord  1.5      another house through the major period lord 1
        Prominent now at 3 or more.  Some influence now from 1.5.  Otherwise not especially emphasized now.
    """
    now = now or datetime.now(timezone.utc)
    c = bundle["analysis"]
    run = running(bundle["dasha"], now)
    if key not in AREAS or not run:
        return {"level": "none", "label": NOW_LABEL["none"], "why": "", "until": None, "score": 0, "links": [], "tech": ""}
    houses = AREAS[key]["houses"]
    own = houses[0]
    md, ad = run["mahadasha"], run["antardasha"]
    score, links, why, until = 0.0, [], [], None
    for per, name, w_own, w_other in ((ad, "sub period", 3.0, 1.5), (md, "major period", 2.0, 1.0)):
        e = c["planets"][per["lord"]]
        touch = set(e.get("owns_houses") or []) | {e["house"]}
        hit = own if own in touch else next((h for h in houses[1:] if h in touch), None)
        if hit is None:
            continue
        score += w_own if hit == own else w_other
        how = "governs" if hit in (e.get("owns_houses") or []) else "sits in"
        links.append({"period": name, "lord": per["lord"], "house": hit, "how": how, "direct": hit == own,
                      "tech": f"{per['lord']} {'rules' if how == 'governs' else 'sits in'} the {_ordinal(hit)} house"})
        until = until or per["end"]
        part = "this part of your chart" if hit == own else "a part of your chart closely tied to this area"
        why.append(f"the planet of your current {name} {how} {part}")
    if len(links) == 2 and md["lord"] == ad["lord"]:          # one planet rules both levels. It is one link, said once
        k = links[0]
        why = [f"the planet that rules both your current major period and its sub period {k['how']} " + ("this part of your chart" if k["direct"] else "a part of your chart closely tied to this area")]
    level = "prominent" if score >= 3 else "some" if score >= 1.5 else "none"
    if (now - datetime.fromisoformat(bundle["dasha"]["birth"])).days / 365.25 < 18 and key in ("marriage", "children", "wealth"):
        level, why = "none", []                              # adult matters are not called current for a young person
    text = ""
    if level != "none":
        text = (why[0][0].upper() + why[0][1:] + (", and " + why[1] if len(why) > 1 else "") + f". That holds until {_date(until)}.")
    return {"level": level, "label": NOW_LABEL[level], "why": text, "until": until if level != "none" else None, "score": score, "links": links,
            "tech": " and ".join(dict.fromkeys(k["tech"] for k in links))}


def _synthesis(key: str, r: dict) -> list[str]:
    pts = [r["synthesis"]["suggests"][-1]]
    if r["category"] in _LEVEL:
        pts.append(meaning(key, r["category"]))
    if r["active_now"]:
        pts.append(f"The running period brings this area forward now, through {_join(r['active_now'])}.")
    return pts


GENERAL_NOTE = ("These readings reflect traditional Jyotisha interpretations. They describe possible themes and periods of emphasis, not certain outcomes. "
                "Astrology is not scientifically established as a predictive method.")


def area_main(bundle: dict, key: str, r: Optional[dict] = None, now: Optional[datetime] = None) -> dict:
    """The default view of one life area. What it represents, what this chart suggests, what to take away,
    and the optional reasoning in up to six parts. Every fact appears once, in the part where it belongs."""
    r = r or area_reading(bundle, key, now)
    syn = r["synthesis"]
    take = meaning(key, r["category"])
    if r["active_now"]:
        take += " Your current planetary period brings this area forward, so its themes are likely to be more noticeable now."
    if key == "health":
        take += " This is not medical advice."
    if key == "wealth":
        take += " This is not financial advice."
    reasoning = list(syn["reasoning"])
    if r["timing"]:
        reasoning.append({"heading": "Dasha timing", "points": r["timing"][:5]})
    prov = syn["provenance"]
    # Only the principles and rules this reading applied. Each carries its own verification status. A citation is shown only if one has been verified.
    principles = [sources.cite(pid) for pid in prov["principles"]] + [sources.cite(rid) for rid in prov["rules"]]
    for p in principles:
        if p["id"] in prov["conditions_met"]:
            p["in_your_chart"] = prov["conditions_met"][p["id"]]
    behind = {"principles": principles, "derivation": prov["derivation"], "not_applied": prov["not_applied"] + [f"{x} Considered, and not relied on." for x in prov.get("considered_not_relied_on", [])],
              "sources": sorted({p["citation"] for p in principles if p["citation"]}),
              "note": ("No classical source is cited for this reading. The principles above are commonly taught in Parashari Jyotisha, and none has yet been verified against a named edition, chapter and verse."
                       if not any(p["citation"] for p in principles) else "Sources shown are those verified for the principles this reading used."),
              "time_note": (f"The D{AREAS[key]['varga']} chart changes with a few minutes of birth time. If the birth time is approximate, give that part less weight." if AREAS[key]["varga"] in TIME_SENSITIVE else "")}
    return {"key": key, "id": AREAS[key]["id"], "label": AREAS[key]["label"], "rating": RATING[r["category"]], "category": r["category"],
            "represents": R.AREA_REPRESENTS[key], "suggests": syn["suggests"], "takeaway": take, "reasoning": [x for x in reasoning if x["points"]],
            "note": GENERAL_NOTE, "active_now": current_influence(bundle, key, now)["level"] == "prominent", "now": current_influence(bundle, key, now), "principles_behind": behind, "provenance": prov}


def _cannot_conclude(key: str, r: dict) -> list[str]:
    pts = []
    if key == "health":
        pts.append("This is not medical advice and no condition is being diagnosed. For any health concern, see a qualified medical professional.")
    if key == "wealth":
        pts.append("This is not financial or investment advice.")
    pts += ["The main factors are weighed by how they interact. Cancellation rules such as Neecha Bhanga are not applied, because their conditions are not evaluated here.",
            "The chart shows tendencies and periods of emphasis. It does not give a date for an event, an amount, a name or a certain outcome.",
            "The rules used are commonly taught Parashari principles. They have not been checked against a classical text by a reviewer, so no verse is cited."]
    if AREAS[key]["varga"] in TIME_SENSITIVE:
        pts.append(f"The D{AREAS[key]['varga']} chart changes with a few minutes of birth time. If the birth time is approximate, give that part less weight.")
    return pts


def area_tables(bundle: dict, key: str) -> list[dict]:
    a, c = AREAS[key], bundle["analysis"]
    rows, roles = [], {}
    for h in a["houses"]:
        hs = c["houses"][str(h)]
        le = c["planets"][hs["lord"]]
        rows.append([_ordinal(h), HOUSE_MEANS[h][0].upper() + HOUSE_MEANS[h][1:], hs["sign"], hs["lord"], f"{le['sign']}, {_ordinal(le['house'])} house",
                     le["dignity"]["status"].capitalize(), ", ".join(hs["occupants"]) or "None", ", ".join(hs["aspected_by"]) or "None"])
        roles.setdefault(hs["lord"], []).append(f"Lord of the {_ordinal(h)}")
        for o in hs["occupants"]:
            roles.setdefault(o, []).append(f"In the {_ordinal(h)}")
    for k in a["karakas"]:
        roles.setdefault(k, []).append("Significator")
    prows = []
    for name in list(PLANETS) + ["Rahu", "Ketu"]:
        if name in roles:
            e = c["planets"][name]
            prows.append([name, ", ".join(roles[name]), e["sign"], _ordinal(e["house"]), e["dignity"]["status"].capitalize(),
                          f"{e['navamsa_sign']}, {e['navamsa_dignity']['status']}", _condition(e)])
    return [{"title": "Houses for this area", "columns": ["House", "Governs", "Sign", "Lord", "Lord placed in", "Lord's dignity", "Planets in the house", "Aspected by"],
             "rows": rows, "note": "Houses are counted by whole sign from the Lagna."},
            {"title": "Planets tied to this area", "columns": ["Planet", "Role here", "Sign", "House", "Dignity", "Navamsa", "Condition"], "rows": prows, "note": ""}]


def _area_answer(bundle: dict, key: str, depth: str, focus: str, now, q: str = "") -> dict:
    r = area_reading(bundle, key, now)
    c, label = bundle["analysis"], r["label"]
    birth = datetime.fromisoformat(bundle["dasha"]["birth"])
    age_now = (now - birth).days / 365.25
    relevant = set(r["relevant_planets"])
    wants_when = bool(re.search(r" when |window|timing| age |what age|how soon|how long|which year|what year| time ", q)) or focus == "when"
    wants_kind = bool(re.search(r"what type|what kind|which type|which kind|what sort|nature of|describe|personality|what will my|how will my|look like|which field|what field|which career|what career|suited", q))

    plain = []
    sup_pts, opp_pts = _fact_points(r["supporting"], 8), _fact_points(r["opposing"], 8)
    direct = PLAIN_CATEGORY[r["category"]].format(x=label.lower())
    if r["category"] != "Insufficient evidence":
        lead = [x for x in r["supporting"] if "chart (D" not in x["text"]]
        drag = [x for x in r["opposing"] if "chart (D" not in x["text"]]
        if lead:
            direct += f" The clearest support. {_english(lead[0]['text'])}"
        if drag:
            direct += f" The main strain. {_english(drag[0]['text'])}"
    plain.append({"heading": "In your chart", "points": _in_your_chart(bundle, key)})
    if r["category"] != "Insufficient evidence":
        plain.append({"heading": "What supports it", "points": sup_pts or [f"No factor in the rule library counts in favour of {label.lower()} in this chart."]})
        plain.append({"heading": "What strains it", "points": opp_pts or [f"No factor in the rule library counts against {label.lower()} in this chart."]})
    plain.append({"heading": "Divisional chart evidence", "points": _varga_points(bundle, key, r)})

    # Timing, in plain words, always for marriage and whenever asked.
    windows = []
    if wants_when or key == "marriage":
        default = (21, 40) if key == "marriage" else (age_now, age_now + 10)
        lo, hi = _age_range(q, default, age_now)
        windows = timing_windows(bundle, relevant, lo, hi, now)
        who = [f"{p} ({_why_relevant(c, key, p)})" for p in sorted(relevant) if _why_relevant(c, key, p)]
        pts = [f"Jyotisha does not name a date. It looks for the planetary periods (Dasha) ruled by the planets tied to {label.lower()} in the chart. Here those are {'; '.join(who)}."]
        strong = [w for w in windows if w["strength"] == "Stronger" and w["status"] != "past"]
        possible = [w for w in windows if w["strength"] == "Possible" and w["status"] != "past"]
        if strong:
            w = strong[0]
            pts.append(f"The strongest window between ages {lo:.0f} and {hi:.0f} is from {_date(w['start'])} to {_date(w['end'])}, around age {w['age_from']:g} to {w['age_to']:g}. Both the Mahadasha ({w['mahadasha']}) and the Antardasha ({w['antardasha']}) belong to those planets."
                       + (f" {len(strong) - 1} more strong window{'s' if len(strong) > 2 else ''} follow{'s' if len(strong) == 2 else ''} and are listed in the table." if len(strong) > 1 else ""))
        if possible:
            w = possible[0]
            pts.append(f"{'A lighter' if strong else 'The first'} window is from {_date(w['start'])} to {_date(w['end'])}, around age {w['age_from']:g} to {w['age_to']:g}, when the Antardasha belongs to {w['antardasha']}."
                       + (" No window in this age range has both the main and the Antardasha ruled by these planets, so these are possible rather than strong." if not strong else ""))
        past = [w for w in windows if w["status"] == "past"]
        if past:
            pts.append(f"{len(past)} earlier window{'s' if len(past) > 1 else ''} in this age range {'have' if len(past) > 1 else 'has'} already passed. The table lists {'them' if len(past) > 1 else 'it'}.")
        if not strong and not possible:
            pts.append(f"No period between ages {lo:.0f} and {hi:.0f} is ruled by those planets. Nothing singles out a window in that range from the Dasha alone.")
        pts.append("These are periods when the subject may come to the fore. They are not a prediction that an event will happen, and personal choice and circumstance decide the rest.")
        plain.insert(0, {"heading": "When" if key != "marriage" else "When, and at what age", "points": pts})

    if wants_kind and key == "marriage":
        h7 = c["houses"]["7"]
        pts = [f"The marriage part of this chart falls in the sign {h7['sign']}. A partner shown by this sign is described as {SIGN_TRAITS[h7['sign']]}."]
        for o in h7["occupants"]:
            pts.append(f"{o} sits in that part of the chart, which is associated with {PARTNER_BY_PLANET[o]}.")
        lord = h7["lord"]
        le = c["planets"][lord]
        pts.append(f"The planet in charge of marriage here is {lord}. It is {PLAIN_DIGNITY[le['dignity']['status']]}, which is associated with {'a capable, well placed partner' if le['dignity']['strength'] >= 2 else 'a partner who faces some struggles of their own' if le['dignity']['strength'] <= -1 else 'an ordinary, balanced picture'}.")
        pts.append("These are general traditional descriptions drawn from the sign and planets involved. They describe a type, not a specific person, and apply the same way to a husband or a wife.")
        plain.insert(1 if windows or wants_when else 0, {"heading": "What kind of partner", "points": pts})
    elif wants_kind and key == "career":
        h10 = c["houses"]["10"]
        pts = [f"The planet in charge of career in this chart is {h10['lord']}. It is associated with {WORK_BY_PLANET[h10['lord']]}."]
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
        plain.append({"heading": "Timing", "points": r["timing"][:5]})
    if r["category"] != "Insufficient evidence":
        plain.append({"heading": "Taken together", "points": _synthesis(key, r)})
    plain.append({"heading": "What the chart cannot tell you", "points": _cannot_conclude(key, r)})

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
                r["synthesis"]["basis"],
                "A single factor never decides an area. Supporting factors show where results come more easily and opposing factors show where effort or delay is traditionally expected.",
                "Periods ruled by the planets listed under timing are when these indications may be most active.",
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
        plain = [{"heading": "What could work against it", "points": opp_pts or ["Nothing in the rule library counts against this area in the chart."]}] + [p for p in plain if p["heading"] != "What strains it"]
        n_op = len(opp_pts)
        direct = (f"{n_op} thing{'s' if n_op != 1 else ''} in your chart count{'' if n_op != 1 else 's'} against {label.lower()}. {'They are' if n_op != 1 else 'It is'} listed first, followed by what helps."
                  if n_op else f"Nothing in the rule library counts against {label.lower()} in your chart.")
    if focus == "rules":
        named = [f"{x['name']}. The rule. {x['condition']} In your chart. {x['chart_facts']} Traditional reading. {R.YOGA_PLAIN.get(x['rule_id'], x['traditional_result'])}" for x in r["rules"]]
        basis = [r["synthesis"]["basis"] + f" That gives the rating {RATING.get(r['category'], r['category'])}."]
        plain = [{"heading": "What this reading is based on", "points": basis + (named or ["No named combination applies to this area in your chart. The reading rests on where the planets tied to this area sit and how strong they are."])
                  + ["These are commonly taught traditional rules. None has yet been checked against a classical text by a reviewer, so no verse is quoted."]},
                 {"heading": "How this area is judged, step by step", "points": [
                     f"First find the houses that govern the matter. Here {_join([_ordinal(h) for h in AREAS[key]['houses']])}.",
                     "Judge the lord of each house by the house it sits in, its dignity, and whether it is combust or retrograde.",
                     "Note the planets in the house and the planets aspecting it. Natural benefics support. Natural malefics press, except in the 3rd, 6th, 10th and 11th houses.",
                     f"Check the natural significator{'s' if len(AREAS[key]['karakas']) > 1 else ''}, here {_join(list(AREAS[key]['karakas']))}.",
                     "Confirm in the divisional chart for the matter. Agreement between the two charts strengthens a reading.",
                     "Ask which Dasha periods are ruled by the planets involved. A promise in the birth chart is expected to show in those periods.",
                     "Principles applied in this reading. " + " ".join(sorted({x["principle"] for x in r["factors"]}))]}] + plain
        direct = f"Here is what the reading of {label.lower()} rests on. The overall assessment stays {str(RATING.get(r['category'], r['category'])).lower()}."

    if focus == "varga":
        v_sup = [x for x in r["supporting"] if "chart (D" in x["text"]]
        v_opp = [x for x in r["opposing"] if "chart (D" in x["text"]]
        block = next(b for b in plain if b["heading"] == "Divisional chart evidence")
        plain = [block] + [b for b in plain if b is not block]
        n = AREAS[key]["varga"]
        lords = []
        for h in AREAS[key]["houses"]:
            if c["houses"][str(h)]["lord"] not in lords and c["houses"][str(h)]["lord"] in PLANETS:
                lords.append(c["houses"][str(h)]["lord"])
        nav_up = [x for x in lords if c["planets"][x]["navamsa_dignity"]["strength"] >= 2 or c["planets"][x]["vargottama"]]
        nav_down = [x for x in lords if c["planets"][x]["navamsa_dignity"]["strength"] == -3]
        good = [_english(x["text"]) for x in v_sup] + [f"In the Navamsa {x} is in {c['planets'][x]['navamsa_sign']}, in {_a(c['planets'][x]['navamsa_dignity']['status'])}"
                                                      + (" and Vargottama." if c["planets"][x]["vargottama"] else ".") for x in nav_up]
        bad = [_english(x["text"]) for x in v_opp] + [f"In the Navamsa {x} is debilitated in {c['planets'][x]['navamsa_sign']}." for x in nav_down]
        charts = "The Navamsa (D9)" if n in (1, 9) else f"The {VARGAS[n][0]} (D{n}) and the Navamsa (D9)"
        verb = "" if n in (1, 9) else "together "
        direct = (f"For {label.lower()}. " + (f"{charts} {verb}strengthen{'s' if n in (1, 9) else ''} the Rāśi chart reading. {good[0]}" if good and not bad
                  else f"{charts} {verb}temper{'s' if n in (1, 9) else ''} the Rāśi chart reading. {bad[0]}" if bad and not good
                  else f"{charts} point{'s' if n in (1, 9) else ''} both ways. In favour. {good[0]} Against. {bad[0]}" if good and bad
                  else f"{charts} neither add{'s' if n in (1, 9) else ''} to nor take{'s' if n in (1, 9) else ''} from the Rāśi chart reading. The house lords are in ordinary dignity there.")
                  + f" The overall assessment stays {str(RATING.get(r['category'], r['category'])).lower()}.")
    if focus == "both":
        s1 = [_english(x["text"]) for x in r["supporting"]][:3]
        o1 = [_english(x["text"]) for x in r["opposing"]][:3]
        why = [f"In favour. {t}" for t in s1] + [f"Against. {t}" for t in o1]
        why.append("These do not cancel. Jyotisha reads a house through several separate things at once, its lord, the planets in it, the planets aspecting it and its natural significator. "
                   "Each speaks to a different side of the same matter, so one can be well placed while another is strained.")
        why.append("In practice this can indicate results that do come, with the strained side showing as the effort, delay or cost attached to them.")
        plain = [{"heading": "Why the chart points both ways", "points": why}] + plain
        direct = (f"{len(r['supporting'])} factor{'s' if len(r['supporting']) != 1 else ''} support {label.lower()} and {len(r['opposing'])} strain it. Both are real readings of different parts of the chart, set side by side below."
                  if r["supporting"] and r["opposing"] else f"For {label.lower()} the factors in this chart point one way. There is no disagreement to explain.")

    from . import interpret
    main = interpret.build(bundle, now)["areas"][key]
    if focus == "all":
        keep = [b for b in plain if b["heading"] not in ("In simple words", "In your chart", "What supports it", "What strains it", "Divisional chart evidence", "Taken together", "What the chart cannot tell you", "Timing")]
        # Blocks that answer the exact question (when, what kind) come first, as before. Then the three part reading.
        plain = keep + [{"heading": "What this area represents", "points": [main["represents"]]}] + area_blocks(main)
        direct = main["assessment"] + " " + main["overall"]
        if re.search(r" house|houses| lord |placement|planet", q):      # a question about the mechanics gets the mechanics, straight away
            plain.append(dict(main["reasoning"][0]))
    limits = list(LIMITS)
    if key == "health":
        limits.insert(0, "This is not medical advice and no condition is being diagnosed. For any health concern, see a qualified medical professional.")
    if key == "wealth":
        limits.insert(0, "This is not financial or investment advice.")
    follow = {"marriage": ["What kind of partner?", "When is the marriage window?"], "career": ["What kind of work suits me?", "When is career most active?"]}.get(key, ["When is this area active?"])
    follow = follow + ["How does my Navamsa bear on this?", "Why do some factors disagree?"]
    return {
        "topic": key, "area_id": AREAS[key]["id"], "title": label, "support_category": r["category"], "rating": RATING[r["category"]], "direct_answer": direct,
        "plain_answer": plain, "windows": windows, "tables": area_tables(bundle, key),
        "sections": sections, "evidence": r["factors"], "rules": r["rules"], "limitations": limits, "main": main, "reasoning": main["reasoning"], "principles_behind": main["principles_behind"], "provenance": main["provenance"], "note": GENERAL_NOTE,
        "suggested_followups": follow + ["What argues against this?", "Explain the rule behind this"],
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
            timing.append(f"{name} is the lord of the running {' and '.join(roles)}, so its significations and houses are active now.")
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
               + ("This is a strong placement. " if st >= 2 else "This is a weakened placement. " if st == -3 else "")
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
            R.PLANET_TONE[R.tone(e)]]})
    else:
        plain.append({"heading": "Is it helpful for you", "points": [e["functional"]["reason"]]})
    if e["conjunct"]:
        plain.append({"heading": "Planets with it", "points": [f"{name} shares its sign with {', '.join(e['conjunct'])}. Planets that share a sign blend what they stand for."]})
    when = []
    for md in bundle["dasha"]["mahadashas"]:
        if md["lord"] == name and md["end"] > bundle["dasha"]["birth"]:
            when.append(f"The {name} Mahadasha runs from {R.day(md['start'])} to {R.day(md['end'])}, from about age {R.age_at(bundle, md['start']):g} to {R.age_at(bundle, md['end']):g}.")
    if nxt:
        when.append(f"The next {name} Antardasha runs from {R.day(nxt[0]['start'])} to {R.day(nxt[0]['end'])}, around age {R.age_at(bundle, nxt[0]['start']):g}.")
    if run and name in (run["mahadasha"]["lord"], run["antardasha"]["lord"]):
        when.insert(0, f"{name} is active right now as a period lord.")
    plain.append({"heading": "When it is most active", "points": when or [f"No {name} period falls in the calculated cycle ahead."]})
    owns = (f", and rules your {' and '.join(_ordinal(h) for h in e['owns_houses'])} house{'s' if len(e['owns_houses']) > 1 else ''}" if name in PLANETS else "")
    summary = (f"{name} sits in {e['sign']} in your {_ordinal(e['house'])} house, in {e['nakshatra']} Nakshatra{owns}. "
               f"{name} stands for {R.STANDS_FOR[name]}. In your chart, {R.strength_sentence(e)}")
    return {"topic": f"planet:{name}", "title": f"{name} in your chart", "support_category": None, "direct_answer": summary, "plain_answer": plain,
            "sections": sections, "evidence": [{"id": f"E{i + 1}", "polarity": "neutral", "text": t, "principle": ""} for i, t in enumerate(facts)],
            "rules": rules, "limitations": LIMITS,
            "suggested_followups": [f"What happens in {name} Dasha?", "What are my yogas?", "Tell me about my career"]}


def _areas_touched(c: dict, planet: str) -> list[str]:
    e = c["planets"][planet]
    hs = set(e.get("owns_houses", [])) | {e["house"]}
    return [a["label"] for a in AREAS.values() if hs & set(a["houses"])]


def _house_answer(bundle: dict, h: int) -> dict:
    c = bundle["analysis"]
    hs = c["houses"][str(h)]
    lord = hs["lord"]
    le = c["planets"][lord]
    used = [a["label"] for a in AREAS.values() if h in a["houses"]]
    pts = [f"The {_ordinal(h)} house governs {HOUSE_MEANS[h]}.",
           f"In your chart it falls in {hs['sign']}, counted by whole sign from {c['lagna']['sign']} Lagna.",
           f"Its lord {lord} sits in the {_ordinal(le['house'])} house in {le['sign']}, in {_a(le['dignity']['status'])}"
           + (f", and is {_condition(le).lower().replace('vargottama', 'Vargottama')}" if _condition(le) != "None" else "") + ".",
           (f"{_join(hs['occupants'])} {'occupies' if len(hs['occupants']) == 1 else 'occupy'} it." if hs["occupants"] else "No planet occupies it."),
           (f"It receives the aspect of {_join(hs['aspected_by'])}." if hs["aspected_by"] else "No planet aspects it.")]
    link = [f"A house lord carries the affairs of its house to the house where it sits. Here {HOUSE_PLAIN[h]} is tied to {HOUSE_PLAIN[le['house']]}." if le["house"] != h
            else "The lord sits in its own house, which is associated with the house looking after itself."]
    if used:
        link.append(f"This house is one of those read for {_join(used)}. Ask about any of them for the full reading.")
    kind = "an angular house, one of the four pillars of the chart" if h in KENDRAS else "a trinal house, read as a house of fortune" if h in TRIKONAS else \
           "a house of difficulty, read for strain and for what is overcome" if h in DUSTHANAS else "a house that improves with time and effort" if h in UPACHAYAS else "a house of middling strength"
    link.insert(0, f"The {_ordinal(h)} is {kind}.")
    rows = [[_ordinal(h), hs["sign"], lord, f"{le['sign']}, {_ordinal(le['house'])} house", le["dignity"]["status"].capitalize(), ", ".join(hs["occupants"]) or "None", ", ".join(hs["aspected_by"]) or "None"]]
    return {"topic": f"house:{h}", "title": f"Your {_ordinal(h)} house", "support_category": None,
            "direct_answer": f"Your {_ordinal(h)} house is {hs['sign']}, ruled by {lord}, which sits in your {_ordinal(le['house'])} house.",
            "plain_answer": [{"heading": "In your chart", "points": pts}, {"heading": "How it is read", "points": link}],
            "tables": [{"title": "The house at a glance", "columns": ["House", "Sign", "Lord", "Lord placed in", "Lord's dignity", "Planets in the house", "Aspected by"], "rows": rows, "note": ""}],
            "sections": [{"title": "Chart evidence", "items": pts}], "evidence": [{"id": f"E{i + 1}", "polarity": "neutral", "text": t, "principle": ""} for i, t in enumerate(pts)],
            "rules": [], "limitations": LIMITS,
            "suggested_followups": ([f"Tell me about {used[0].lower()}"] if used else []) + [f"Tell me about {lord}", "What is my current Dasha?"]}


def _navamsa_answer(bundle: dict) -> dict:
    c = bundle["analysis"]
    rows, up, down, vg = [], [], [], []
    for n in PLANETS:
        e = c["planets"][n]
        a, b = e["dignity"]["strength"], e["navamsa_dignity"]["strength"]
        change = "Vargottama" if e["vargottama"] else "Stronger" if b > a else "Weaker" if b < a else "Similar"
        (vg if e["vargottama"] else up if b > a else down if b < a else []).append(n)
        rows.append([n, e["sign"], e["dignity"]["status"].capitalize(), e["navamsa_sign"], e["navamsa_dignity"]["status"].capitalize(), change])
    for n in ("Rahu", "Ketu"):
        e = c["planets"][n]
        rows.append([n, e["sign"], "Not assigned", e["navamsa_sign"], "Not assigned", "Vargottama" if e["vargottama"] else "Not rated"])
    pts = [f"Your Navamsa Lagna is {c['lagna']['navamsa_sign']}" + (", the same sign as your birth Lagna, which is called Vargottama." if c["lagna"]["vargottama"] else f". Your birth Lagna is {c['lagna']['sign']}."),
           "The Navamsa (D9) divides each sign into nine parts of 3 degrees 20 minutes. Jyotisha uses it to test the strength a planet shows in the birth chart, and for marriage and dharma.",
           (f"{_join(vg)} {'holds' if len(vg) == 1 else 'hold'} the same sign in both charts, read as added strength." if vg else "No planet holds the same sign in both charts."),
           (f"{_join(up)} {'is' if len(up) == 1 else 'are'} in better dignity in the Navamsa than in the birth chart, which is associated with strength that shows more over time." if up else "No planet is in better dignity in the Navamsa than in the birth chart."),
           (f"{_join(down)} {'is' if len(down) == 1 else 'are'} in weaker dignity in the Navamsa, which is associated with a promise that delivers less than it first appears." if down else "No planet falls to weaker dignity in the Navamsa.")]
    return {"topic": "navamsa", "title": "Your Navamsa", "support_category": None,
            "direct_answer": f"Your Navamsa Lagna is {c['lagna']['navamsa_sign']}. " + (f"{_join(vg)} {'is' if len(vg) == 1 else 'are'} Vargottama. " if vg else "")
                             + f"{len(up)} planet{'s' if len(up) != 1 else ''} gain{'s' if len(up) == 1 else ''} dignity in the Navamsa and {len(down)} lose{'s' if len(down) == 1 else ''} it.",
            "plain_answer": [{"heading": "What the Navamsa shows", "points": pts},
                             {"heading": "What it cannot tell you", "points": ["The Navamsa Lagna changes about every 13 minutes. If the birth time is approximate, read the planets' Navamsa signs and treat the Navamsa Lagna with caution.",
                                                                              "The Navamsa is a division of the birth chart. It is not a separate chart of a different moment."]}],
            "tables": [{"title": "Birth chart and Navamsa side by side", "columns": ["Planet", "Rāśi sign", "Rāśi dignity", "Navamsa sign", "Navamsa dignity", "In the Navamsa"], "rows": rows,
                        "note": "Dignity uses natural relationships. No dignity is assigned to Rahu and Ketu."}],
            "sections": [{"title": "Chart evidence", "items": pts}], "evidence": [], "rules": [], "limitations": LIMITS,
            "suggested_followups": ["Tell me about marriage", "Which planets are strong for me?", "What is my current Dasha?"]}


def areas_summary(bundle: dict, now: Optional[datetime] = None) -> list[dict]:
    """One line for each of the 16 life areas. The rating, the houses read, and the counts behind the rating."""
    now = now or datetime.now(timezone.utc)
    out = []
    for key, a in AREAS.items():
        r = area_reading(bundle, key, now)
        c = bundle["analysis"]
        lords = []
        for h in a["houses"]:
            if c["houses"][str(h)]["lord"] not in lords:
                lords.append(c["houses"][str(h)]["lord"])
        out.append({"id": a["id"], "key": key, "label": a["label"], "definition": a["definition"], "rating": RATING[r["category"]],
                    "houses": [_ordinal(h) for h in a["houses"]], "lords": lords, "supporting": len(r["supporting"]), "opposing": len(r["opposing"]),
                    "active_now": current_influence(bundle, key, now)["level"] == "prominent", "now": current_influence(bundle, key, now)})
    run = running(bundle["dasha"], now)
    out.append({"id": T.ID_OF[T.TIMING_KEY], "key": T.TIMING_KEY, "label": T.LABEL[T.TIMING_KEY], "definition": T.DEFINITION[T.TIMING_KEY],
                "rating": "Timing overview", "houses": [], "lords": [run["mahadasha"]["lord"], run["antardasha"]["lord"]] if run else [],
                "supporting": 0, "opposing": 0, "active_now": False, "now": {"level": "none", "label": "", "why": ""}})
    return out


def _period_reason(c: dict, key: str, lord: str) -> str:
    """Why a Dasha lord bears on one area. The houses of the area it rules or occupies, or its role as significator."""
    a, e = AREAS[key], c["planets"][lord]
    hs = [h for h in a["houses"] if h in (e.get("owns_houses") or [])]
    if hs:
        return f"{lord} rules the {' and '.join(_ordinal(h) for h in hs)} house"
    if e["house"] in a["houses"]:
        return f"{lord} sits in the {_ordinal(e['house'])} house"
    if lord in a["karakas"]:
        return f"{lord} is a natural significator of this area"
    asp = [h for h in a["houses"] if h in (e.get("aspects_houses") or [])]
    if asp:
        return f"{lord} aspects the {' and '.join(_ordinal(h) for h in asp)} house"
    return f"{lord} is tied to this area through the planets above"


def _timing_answer(bundle: dict, now: datetime) -> dict:
    """Life Phases, Turning Points & Timing. Integrative. Built from the Dasha periods and the other fifteen areas."""
    c, d = bundle["analysis"], bundle["dasha"]
    run = running(d, now)
    blocks = []
    if not run:
        return {"topic": T.TIMING_KEY, "area_id": T.ID_OF[T.TIMING_KEY], "title": T.LABEL[T.TIMING_KEY], "support_category": None, "rating": "Timing overview",
                "direct_answer": "No Vimshottari period is running for this date.", "plain_answer": [], "sections": [], "evidence": [], "rules": [],
                "limitations": LIMITS, "suggested_followups": ["Give me my full reading"]}
    levels = [("Mahadasha, the major period", run["mahadasha"]), ("Antardasha, the sub period", run["antardasha"])]
    if run.get("pratyantardasha"):
        levels.append(("Pratyantardasha, the sub sub period", run["pratyantardasha"]))
    pts = []
    for name, per in levels:
        e = c["planets"][per["lord"]]
        pts.append(f"{name}. {per['lord']}, from {_date(max(per['start'], d['birth']))} to {_date(per['end'])}. {per['lord']} sits in {e['sign']} in your "
                   f"{_ordinal(e['house'])} house" + (f" and rules the {' and '.join(_ordinal(h) for h in e['owns_houses'])}" if e.get("owns_houses") else "") + ".")
    blocks.append({"heading": "The periods running now", "points": pts})
    emph = []
    for lvl in ("prominent", "some"):
        for k in AREAS:
            inf = current_influence(bundle, k, now)
            if inf["level"] == lvl:
                emph.append(f"{AREAS[k]['label']}. {inf['label']}. {inf['tech']}.")
    blocks.append({"heading": "Areas given traditional emphasis now, and why", "points": list(dict.fromkeys(emph)) or ["The running lords rule or occupy none of the houses read for the fifteen areas."]})
    cond = []
    for lord in dict.fromkeys([run["mahadasha"]["lord"], run["antardasha"]["lord"]]):
        e = c["planets"][lord]
        good = [x for x in (_a(e["dignity"]["status"]) if e["dignity"]["strength"] >= 2 else "", "a kendra or trikona placement" if e["house"] in (1, 4, 5, 7, 9, 10) else "") if x]
        hard = [x for x in ("debilitation" if e["dignity"]["status"] == "debilitated" else "", "combustion" if e.get("combust", {}).get("is_combust") else "",
                            f"placement in the {_ordinal(e['house'])}, a house of difficulty" if e["house"] in (6, 8, 12) else "") if x]
        cond.append(f"{lord}. Supporting, {', '.join(good) if good else 'nothing marked by the rules here'}. Complicating, {', '.join(hard) if hard else 'nothing marked by the rules here'}.")
    blocks.append({"heading": "What supports and what complicates these periods", "points": cond})
    cur = next(m for m in d["mahadashas"] if m["start"] == run["mahadasha"]["start"])
    ahead = [a for a in cur["antardashas"] if a["start"] > run["antardasha"]["start"]][:3]
    nxt = [f"{run['mahadasha']['lord']} Mahadasha, {a['lord']} Antardasha begins {_date(a['start'])}." for a in ahead]
    after = next((m for m in d["mahadashas"] if m["start"] == run["mahadasha"]["end"]), None)
    if after:
        nxt.append(f"The {after['lord']} Mahadasha begins {_date(after['start'])}.")
    blocks.append({"heading": "Upcoming boundaries", "points": nxt})
    blocks.append({"heading": "What the chart cannot tell you", "points": ["A period boundary is a change of emphasis. It is not the date of an event, and no event is promised.",
                                                                           "Dates use a year of 365.25 days and are stated in UTC. Other programs can differ by a few days."]})
    return {"topic": T.TIMING_KEY, "area_id": T.ID_OF[T.TIMING_KEY], "title": T.LABEL[T.TIMING_KEY], "support_category": None, "rating": "Timing overview",
            "direct_answer": f"You are in the {run['mahadasha']['lord']} Mahadasha, the major period, and within it the {run['antardasha']['lord']} Antardasha, the sub period. "
                             "Together they point to the areas listed below. They mark emphasis, not events.",
            "plain_answer": blocks, "tables": dasha_tables(bundle, now)[:2], "sections": [], "evidence": [], "rules": [], "limitations": LIMITS,
            "suggested_followups": ["What does my current Dasha mean in everyday terms?", "How will my career and finances develop in this Mahadasha?", "Give me my full reading"]}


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
                 f"{R.day(u['start'])} to {R.day(u['end'])} (age {R.age_at(bundle, u['start']):g} to {R.age_at(bundle, u['end']):g}). {u['mahadasha']} Mahadasha, {u['antardasha']} Antardasha. The focus turns to {R.themes(c, u['antardasha'])}. {R.TONE_TEXT[R.tone(c['planets'][u['antardasha']])]}"
                 for u in nxt[:5]]},
             {"heading": "How periods work", "points": [
                 f"Your life is divided into planetary periods that add up to 120 years. Your birth star, {d['birth_nakshatra']}, set the first one. Each Mahadasha has nine Antardashas.",
                 "A period brings forward what its planet stands for and the parts of life that planet is in charge of in your chart."]}]
    from . import interpret
    per = interpret.build(bundle, now)["periods"]
    plain = [dict(x) for x in per["sections"] if x["points"]] + [plain[2]]
    return {"topic": "dasha", "title": "Your current life chapter", "support_category": None, "plain_answer": plain,
            "tables": dasha_tables(bundle, now) + [outlook_table(bundle, now, 5.0)],
            "direct_answer": per["sections"][0]["points"][0] + f" This is your {run['mahadasha']['lord']} Mahadasha, with the {run['antardasha']['lord']} Antardasha running inside it.",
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
        tr.append(f"Sade Sati is {'active, ' + ss['phase'] if ss['active'] else 'not active'}. {ss['definition']}" + (" It is associated with a period of pressure, responsibility and maturing. It is not a prediction of any particular event." if ss["active"] else ""))
        sections.append({"title": "Transits now", "items": tr})
        sections.append({"title": "Sign changes of the slow planets", "items": [f"{i['planet']} enters {i['enters']} on {_date(i['at'])}, the {_ordinal(i['house_from_moon'])} from the natal Moon." for i in t["ingresses"]] or ["No sign change in this window."]})
    sections.append({"title": "How to read this", "items": [
        "Dasha shows which natal planets are active. Transits show the passing background. Jyotisha gives the Dasha more weight.",
        "A period activates the areas listed for its lord. Whether it does so smoothly or with effort follows that planet's dignity and placement.",
        "Dates are calculated period boundaries. They are not dates of events."]})
    first = rows[0] if rows else None
    direct = (f"Over the next {years:g} years the chart passes through {len(rows)} Antardasha periods, starting with {first['mahadasha']} Mahadasha, {first['antardasha']} Antardasha. "
              "Each is listed with the areas of life its lord connects to in this chart. This is a map of traditional timing, not a forecast of events.") if first else INSUFFICIENT
    if first:
        direct = f"Here are the next {years:g} years, period by period. It shows which parts of life come into focus and when. It is a map of timing, not a forecast of events."
    return {"topic": "outlook", "title": f"Your next {years:g} years", "support_category": None, "direct_answer": direct,
            "plain_answer": R.outlook_blocks(bundle, now, years)[1:],
            "tables": [outlook_table(bundle, now, years)],
            "sections": sections, "evidence": [], "rules": [], "limitations": LIMITS,
            "suggested_followups": ["Tell me about my career", "What is my current Dasha?", "What are my yogas?"]}


AREA_PARTS = (("What your chart says", "interpretation"), ("Your strengths here", "strengths"), ("What may take effort", "challenges"),
              ("In everyday life", "everyday"), ("Timing", "timing"))


def area_blocks(main: dict) -> list[dict]:
    """The six parts of a life area reading, in the order every feature shows them."""
    return [{"heading": h, "points": main[k]} for h, k in AREA_PARTS if main[k]] + [{"heading": "Overall assessment", "points": [main["takeaway"]]}]


YOGA_PARTS = (("What it means for you", "in_life"), ("What strengthens it", "strengthens"), ("What limits it", "limits"), ("When it may become relevant", "timing"))


def _yoga_blocks(bundle: dict, now=None) -> list[dict]:
    from . import interpret
    y = interpret.build(bundle, now)["yogas"]
    out = [{"heading": "How the combinations in your chart stand together", "points": y["synthesis"]}]
    for e in y["established"]:
        pts = []
        for head, k in YOGA_PARTS:
            if e[k]:
                pts.append(head + ". " + " ".join(e[k]))
        pts.append("In your chart, overall. " + e["conclusion"])
        out.append({"heading": f"{e['name']}. {e['status']}", "points": pts})
    if y["partial"]:
        out.append({"heading": "Partly formed", "points": [f"{x['name']}. {x['text']}" for x in y["partial"]]})
    if y["not_evaluated"]:
        out.append({"heading": "Not evaluated", "points": [f"{x['name']}. {x['text']}" for x in y["not_evaluated"]]})
    if y["not_established"]:
        out.append({"heading": "Checked and not formed", "points": [", ".join(y["not_established"]) + "."]})
    return out


def _yoga_answer(bundle: dict, now=None) -> dict:
    from . import interpret
    y = interpret.build(bundle, now)["yogas"]
    est = y["established"]
    rs = [r for r in bundle["rules"] if r["kind"] == "yoga"]
    direct = (f"{est[0]['name']} matters most in your chart. " + est[0]["conclusion"].split(" Note that")[0] if est
              else "None of the combinations tested is fully formed in your chart. That is common, and it is not a bad sign.")
    return {"topic": "yogas", "title": "Yogas in your chart and what they mean for you", "support_category": None, "plain_answer": _yoga_blocks(bundle, now),
            "direct_answer": direct,
            "sections": [{"title": e["name"] + ", the astrological reasoning", "items": ["Traditional meaning. " + e["traditional"]] + ["Why it forms in your chart. " + " ".join(e["in_chart"])] + ["Rule. " + e["reasoning"]["rule"]] + e["reasoning"]["conditions"]
                          + (["Role for this Lagna. " + ". ".join(e["reasoning"]["roles"]) + "."] if e["reasoning"]["roles"] else [])
                          + (["Where authorities differ. " + e["reasoning"]["disputed"]] if e["reasoning"]["disputed"] else [])} for e in est]
            + [{"title": "Note", "items": [y["note"], "A yoga is declared only when every required condition is satisfied. The library is small and does not cover every classical yoga."]}],
            "tables": [], "evidence": [], "rules": rs, "limitations": LIMITS, "suggested_followups": ["Tell me about my career", "What is my current Dasha?", "What about the next period?"]}


def _yoga_names():
    from .rules import RULES
    return [r for r in RULES if r.kind == "yoga"]


def _when_active(bundle: dict, r: dict, now: datetime) -> str:
    birth = datetime.fromisoformat(bundle["dasha"]["birth"])
    age_now = (now - birth).days / 365.25
    run = running(bundle["dasha"], now)
    rel = set(r["relevant_planets"])
    inf = current_influence(bundle, r.get("key"), now)
    if inf["level"] != "none":
        return f"{inf['label']}. {inf['why']}"
    ahead = [w for w in timing_windows(bundle, set(r["relevant_planets"]), age_now, age_now + 15, now) if w["status"] == "ahead"]
    if ahead:
        w = ahead[0]
        why = ""
        if r.get("key") in AREAS:
            lord = w["antardasha"] if w["antardasha"] in rel else w["mahadasha"]
            why = f" That is the {w['mahadasha']} Mahadasha, {w['antardasha']} Antardasha. {_period_reason(bundle['analysis'], r['key'], lord)}."
        return f"Comes into focus next from {_date(w['start'])} to {_date(w['end'])}, around age {w['age_from']:g} to {w['age_to']:g}.{why}"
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
    out = [{"title": "Mahadashas", "columns": ["Planet", "From", "To", "Age", ""], "rows": main,
            "note": "Each Mahadasha is ruled by one planet. Dates are calculated boundaries, not events."}]
    if run:
        cur = next(m for m in d["mahadashas"] if m["start"] == run["mahadasha"]["start"])
        sub = [[ad["lord"], _date(ad["start"]), _date(ad["end"]), f"{R.age_at(bundle, ad['start']):g} to {R.age_at(bundle, ad['end']):g}",
                "Now" if ad["start"] == run["antardasha"]["start"] else ""] for ad in cur["antardashas"]]
        out.append({"title": f"Antardashas inside the current {cur['lord']} Mahadasha", "columns": ["Planet", "From", "To", "Age", ""], "rows": sub, "note": ""})
        cur_ad = next(a for a in cur["antardashas"] if a["start"] == run["antardasha"]["start"])
        fine = [[pd["lord"], _date(pd["start"]), _date(pd["end"]), "Now" if pd["start"] == run["pratyantardasha"]["start"] else ""] for pd in cur_ad["pratyantardashas"]]
        out.append({"title": f"Pratyantardashas inside the current {cur['lord']} Mahadasha, {cur_ad['lord']} Antardasha", "columns": ["Planet", "From", "To", ""], "rows": fine, "note": ""})
    return out


def outlook_table(bundle: dict, now: datetime, years: float) -> dict:
    c = bundle["analysis"]
    rows = []
    for u in upcoming(bundle["dasha"], now, years):
        e = c["planets"][u["antardasha"]]
        rows.append([f"{u['mahadasha']} / {u['antardasha']}", "Now" if u["is_current"] else _date(u["start"]), _date(u["end"]),
                     f"{R.age_at(bundle, u['start']):g} to {R.age_at(bundle, u['end']):g}", R.themes(c, u["antardasha"]).capitalize(), R.tone(e).capitalize()])
    return {"title": f"The next {years:g} years, period by period", "columns": ["Main / Antardasha", "From", "To", "Age", "What comes into focus", "Expected tone"],
            "rows": rows, "note": "Supportive means effort is more likely to be rewarded. Demanding means patience is more likely to be needed. Mixed is in between."}


def _overview_answer(bundle: dict, now) -> dict:
    c = bundle["analysis"]
    rec = bundle["record"]["birth_identity"]
    technical, themes, best, hard = [], [], [], []
    for key, a in AREAS.items():
        r = area_reading(bundle, key, now)
        rating = RATING[r["category"]]
        pts = [meaning(key, r["category"])]
        pts.append("Timing. " + _when_active(bundle, r, now))
        themes.append({"heading": f"{r['label']} ({rating})", "points": pts})
        technical.append(f"{r['label']}. {r['category']} ({len(r['supporting'])} supporting, {len(r['opposing'])} opposing factors).")
        if rating == "Favourable":
            best.append(r["label"].lower())
        elif rating == "Needs more effort":
            hard.append(r["label"].lower())
    run = running(bundle["dasha"], now)
    glance = {"heading": "You at a glance", "points": [
        f"Your Lagna, the rising sign, is {rec['lagna']}. Your Janma Rashi, the Moon sign, is {rec['janma_rashi']}. Your Janma Nakshatra is {rec['janma_nakshatra']}, Pada {rec['nakshatra_pada']}."]
        + ([f"You are in the {run['mahadasha']['lord']} Mahadasha until {_date(run['mahadasha']['end'])}, and in its {run['antardasha']['lord']} Antardasha until {_date(run['antardasha']['end'])}."] if run else [])}
    from . import interpret
    full = interpret.build(bundle, now)
    glance = None
    direct = full["overview"]["points"][0]
    themes = [{"heading": h["heading"], "points": [full["areas"][k]["overall"]] + full["areas"][k]["timing"][:1]} for h, k in zip(themes, AREAS)]
    return {"topic": "overview", "title": "Your full reading", "support_category": None,
            "direct_answer": direct,
            "plain_answer": [dict(x) for x in full["overview"]["sections"]] + themes + [{"heading": "Yogas in your chart", "points": full["yogas"]["synthesis"]}],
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


def _simple_chart_answer(bundle: dict, now) -> dict:
    """The whole chart in everyday words. Each line names the chart fact it comes from."""
    from . import guide
    g = {x["term"]: x for x in guide.glossary(bundle)}
    c, run = bundle["analysis"], running(bundle["dasha"], now)
    ll = c["planets"][c["lagna"]["lord"]]
    audit = guide.yoga_audit(bundle)
    present = [y["name"] for y in audit if y["status"] == guide.ESTABLISHED]
    blocks = [
        {"heading": "Your rising sign", "points": [f"{g['Lagna']['plain']} {g['Lagna']['in_your_chart']}",
                                                   f"{c['lagna']['sign']} is ruled by {c['lagna']['lord']}, so {c['lagna']['lord']} is the planet an astrologer looks at first. "
                                                   f"It sits in your {_ordinal(ll['house'])} house, the house of {HOUSE_PLAIN[ll['house']]}."]},
        {"heading": "Your Moon sign and birth star", "points": [f"{g['Rashi']['plain']} {g['Rashi']['in_your_chart']}", f"{g['Nakshatra']['plain']} {g['Nakshatra']['in_your_chart']}",
                                                                f"{g['Pada']['plain']} {g['Pada']['in_your_chart']}"]},
        {"heading": "Your planets", "points": [f"{n} is in {e['sign']}, in your {_ordinal(e['house'])} house of {HOUSE_PLAIN[e['house']]}." for n, e in c["planets"].items()]},
        {"heading": "The period you are in", "points": [x["text"] for x in guide.dasha_simple(bundle)["cards"][2:3]] or ["No period is running for this date."]},
        {"heading": "Named combinations", "points": [(f"The rules here find {len(present)} yogas whose conditions are all met. {', '.join(present)}." if present else "The rules here find none of their yogas fully formed.")
                                                     + " Ask which yogas are actually present to see each condition."]},
        {"heading": "What to keep in mind", "points": ["These lines describe where things are in your chart and what is read from them. They describe tendencies, never fixed events.",
                                                       "No single placement decides anything. An astrologer weighs the whole chart."]},
    ]
    return {"topic": "simple", "title": "Your birth chart in simple English", "support_category": None,
            "direct_answer": f"You were born with {c['lagna']['sign']} rising and the Moon in {bundle['record']['birth_identity']['janma_rashi']}, in the star {bundle['record']['birth_identity']['janma_nakshatra']}."
                             + (f" You are now in the {run['mahadasha']['lord']} major period." if run else ""),
            "plain_answer": blocks, "sections": [], "evidence": [], "rules": [], "limitations": LIMITS,
            "suggested_followups": ["What does my Nakshatra mean?", "What does my current Dasha mean in everyday terms?", "Which yogas are actually present?", "How does my chart relate to my career?"]}


def _nakshatra_answer(bundle: dict) -> dict:
    """What the birth Nakshatra is, with the facts of this chart. Trait lists for each Nakshatra are not included, because none has been reviewed."""
    rec, c = bundle["record"], bundle["analysis"]
    b, moon = rec["birth_identity"], rec["grahas"]["Moon"]
    lord = b["nakshatra_lord"]
    le = c["planets"][lord]
    nav = RASHIS[bundle["vargas"]["9"]["placements"]["Moon"] - 1][0]
    blocks = [
        {"heading": "In simple words", "points": ["Your birth Nakshatra is the star group the Moon was passing through when you were born. There are 27, each a little over 13 degrees wide. "
                                                  "It adds a finer layer to the Moon sign.", "A Pada is one of four quarters of a Nakshatra."]},
        {"heading": "In your chart", "points": [f"Your Moon is at {moon['degrees_in_rashi_dms']} of {moon['rashi']}, which falls in {b['janma_nakshatra']}, Pada {b['nakshatra_pada']}.",
                                                f"{b['janma_nakshatra']} is ruled by {lord}. {lord} stands for {R.STANDS_FOR[lord]}.",
                                                f"In your chart {lord} sits in {le['sign']}, in your {_ordinal(le['house'])} house of {HOUSE_PLAIN[le['house']]}.",
                                                f"Pada {b['nakshatra_pada']} places your Moon in {nav} in the Navamsa, the ninth divisional chart."]},
        {"heading": "Why it matters", "points": [f"The Nakshatra lord sets the first planetary period of your life. Yours began in the {bundle['dasha']['starting_lord']} Mahadasha.",
                                                 f"An astrologer reads the star's lord, {lord}, and its place in your chart alongside the Moon itself."]},
        {"heading": "A practical example", "points": [f"Since {lord} sits in the house of {HOUSE_PLAIN[le['house']]}, an astrologer might explore how your emotional needs connect with {HOUSE_PLAIN[le['house']]}. "
                                                      "This is an illustration of how the reasoning works. It does not say that anything happened or will happen."]},
        {"heading": "What the chart cannot tell you", "points": ["Lists of personality traits for each Nakshatra vary between authors. None has been reviewed for this application, so none is given here."]},
    ]
    return {"topic": "nakshatra", "title": f"Your birth star, {b['janma_nakshatra']}", "support_category": None,
            "direct_answer": f"Your Janma Nakshatra is {b['janma_nakshatra']}, Pada {b['nakshatra_pada']}, ruled by {lord}.",
            "plain_answer": blocks, "sections": [], "evidence": [], "rules": [], "limitations": LIMITS,
            "suggested_followups": [f"Why is {lord} important in my chart?", "What is my current Dasha?", "Explain my birth chart in simple English"]}


def _next_period_answer(bundle: dict, context_topic: Optional[str], now) -> dict:
    """The sub period that follows the running one, read for the subject already under discussion when there is one."""
    from . import interpret
    c = bundle["analysis"]
    nxt = [u for u in upcoming(bundle["dasha"], now, 25.0) if not u["is_current"]]
    if not nxt:
        return _fallback("No later period falls inside the cycle calculated for this chart.")
    u = nxt[0]
    md, ad = u["mahadasha"], u["antardasha"]
    e = c["planets"][ad]
    k = interpret.synthesis.condition(c, ad)
    pts = [f"After the period you are in comes {md} Mahadasha, {ad} Antardasha, from {_date(u['start'])} to {_date(u['end'])}.",
           f"{ad} sits in your {_ordinal(e['house'])} house of {HOUSE_PLAIN[e['house']]}" + (f" and looks after {R.houses_plain(e['owns_houses'])}" if e.get("owns_houses") else "") + ". Those are the matters it brings forward.",
           {"firm": f"{ad} is in good condition in your chart, so its period tends to deliver what it stands for with less friction.",
            "moderate": f"{ad} is in average condition in your chart, so its period tends to give steady, unremarkable results in those matters.",
            "qualified": f"{ad} is well placed in one respect and strained in another, so its period tends to give results that come with conditions.",
            "weak": f"{ad} is under strain in your chart, so its period tends to ask for patience in those matters."}[k["verdict"]]]
    full = interpret.build(bundle, now)
    title = f"The next period, {md} and {ad}"
    topic = "dasha"
    if context_topic in AREAS:
        a = full["areas"][context_topic]
        why = _why_relevant(c, context_topic, ad)
        pts.append(f"For {a['label']}, which you were asking about, {ad} {why}. So this area is in focus in that period." if why
                   else f"For {a['label']}, which you were asking about, {ad} has no direct tie to the area. It runs on its natal promise in that period. {a['overall']}")
        title = f"{a['label']} in the next period"
        topic = context_topic
    elif context_topic == "yogas":
        live = [y["name"] for y in full["yogas"]["established"] if ad in y["planets"] or md in y["planets"]]
        pts.append(f"Among your yogas, {', '.join(live)} involve{'s' if len(live) == 1 else ''} the lord of that period, so {'it comes' if len(live) == 1 else 'they come'} forward then." if live
                   else "None of your established yogas involves the lords of that period, so they stay in the background then.")
        topic = "yogas"
    focus = [x["label"] for x in full["areas"].values() if ad in area_reading(bundle, x["key"], now)["relevant_planets"]][:4]
    if focus and context_topic not in AREAS:
        pts.append("The areas of life most connected with it are " + ", ".join(focus) + ".")
    return {"topic": topic, "title": title, "support_category": None, "direct_answer": pts[0], "plain_answer": [{"heading": "What the next period brings forward", "points": pts[1:]}],
            "sections": [], "tables": [], "evidence": [], "rules": [], "limitations": LIMITS, "suggested_followups": ["What is my current Dasha?", "Which yogas are most important in my chart?", "Give me my full reading"]}


def _clarify(title: str, text: str, follow: list[str]) -> dict:
    """The question was understood but needs one more detail. Nothing is guessed."""
    return {"topic": "clarify", "title": title, "support_category": None, "direct_answer": text, "plain_answer": [], "sections": [],
            "evidence": [], "rules": [], "limitations": [], "suggested_followups": follow}


def _refusal(title: str, text: str) -> dict:
    return {"topic": "declined", "title": title, "support_category": None, "direct_answer": text, "sections": [], "evidence": [], "rules": [],
            "limitations": LIMITS, "suggested_followups": ["Tell me about health and vitality", "Give me an overview"]}


def ask(bundle: dict, question: str, depth: str = "detailed", context_topic: Optional[str] = None,
        now: Optional[datetime] = None) -> dict:
    """Route a question and build an answer from chart evidence only."""
    now = now or datetime.now(timezone.utc)
    depth = depth if depth in ("simple", "detailed", "expert", "teach") else "detailed"
    if context_topic and T.resolve(context_topic):
        context_topic = T.resolve(context_topic)              # a canonical id or an older name, mapped to the engine key
    q = " " + re.sub(r"[^a-z0-9 ]", " ", question.lower()) + " "

    if re.search(r" (die|death|dying|lifespan|life span|longevity|how long will i live|suicide) ", q):
        ans = _refusal("This is not something I will predict",
                       "I do not predict death or length of life. No chart factor is treated here as fixing either. If you are worried about your health, please speak with a qualified medical professional. If you are in distress, please reach out to someone you trust or a local support line.")
    elif re.search(r"lucky (number|colou?r|day|stone|gem)|gemstone|gem stone|remed|mantra|pooja|puja|numerolog|palm|tarot|compatib|match ?making|horoscope match|kundli match", q):
        ans = _fallback("This application has no verified rules for lucky numbers or colours, gemstones, remedies, mantras or chart matching.")
    else:
        if re.search(r"technical|traditional interpretation|in detail|more detail|advanced", q):
            depth = "expert"
        planet = next((p for p in GRAHAS if f" {p.lower()} " in q), None)
        # The area with the most matching keywords wins. Ties go to the earlier area.
        q_words = re.sub(r" (\d{1,2})(?:st|nd|rd|th)? house | house (\d{1,2}) ", " ", q)      # a numbered house is not the home
        scores = {k: sum(1 for w in a["words"] if re.search(rf" {re.escape(w)}", q_words)) for k, a in AREAS.items()}
        area = max(scores, key=lambda k: scores[k]) if max(scores.values()) > 0 else None
        focus = "both" if re.search(r"contradictory|two factors|conflict|disagree|both good and|mixed signals|pull in different", q) else \
                "varga" if re.search(r"navamsa|navamsha| d9 |divisional|varga|dasamsa|dashamsha| d10 |saptamsa| d7 ", q) else \
                "against" if re.search(r"against|contradict|weak|negative|downside|what could go wrong", q) else \
                "rules" if re.search(r"which rule|what rule|rules| rule |source|classical|how did you|why do you say|evidence|reasoning", q) else "all"
        hm = re.search(r" (\d{1,2})(?:st|nd|rd|th)? house | house (\d{1,2}) ", q)
        house = int(hm.group(1) or hm.group(2)) if hm and 1 <= int(hm.group(1) or hm.group(2)) <= 12 else None
        if re.search(r"teach|learning jyotisha|as if i am learning|explain the principle", q):
            depth = "teach"
        if re.search(r"simple|simply|in short|briefly", q):
            depth = "simple"
        wants_time = re.search(r" when |timing| active |window", q)
        if wants_time and focus == "all":
            focus = "when"
        if re.search(r"next (period|dasha|dasa|antardasha|sub ?period|phase|bhukti)|period after|after this period|what comes next|following period", q) and not area and not planet:
            ans = _next_period_answer(bundle, context_topic, now)
        elif any(w in q for w in TIMING_WORDS) and not area:
            ans = _timing_answer(bundle, now)
        elif re.search(r"simple english|plain english|explain my (birth )?chart|for a beginner|i am new to", q) and not area and not planet:
            ans = _simple_chart_answer(bundle, now)
        elif re.search(r"nakshatra|birth star| pada ", q) and not planet and not area:
            ans = _nakshatra_answer(bundle)
        elif re.search(r"planetary positions?|planet positions?|positions? of (the |my )?planets|where are my planets", q):
            ans = _planets_answer(bundle)
            ans.update({"title": "Your planetary positions", "direct_answer": "Here is where each planet stood at your birth.", "plain_answer": []})
        elif re.search(r"which planets?|favou?rable planets?|planets? (are|is) (good|bad|strong|weak|favou?rable|helpful)|exalted|debilitated|strong planets?|weak planets?|benefic|malefic|all (my )?planets|my planets", q) and not planet:
            ans = _planets_answer(bundle)
        elif re.search(r"overview|summary|overall|general outlook|everything|whole chart|full reading|my reading|about me|about my chart|my horoscope|my kundli", q) and not area:
            ans = _overview_answer(bundle, now)
        elif re.search(r"yoga", q):
            ans = _yoga_answer(bundle, now)
        elif re.search(r"future|next \w+ years|coming years|upcoming|outlook|forecast|years ahead|next year|transit|sade sati|20[2-9][0-9]", q) and not area:
            m = re.search(r"next (\d+|one|two|three|five|ten) years", q)
            n = {"one": 1, "two": 2, "three": 3, "five": 5, "ten": 10}.get(m.group(1), None) if m else None
            if m and n is None:
                n = int(m.group(1))
            ans = _outlook_answer(bundle, now, float(min(max(n or 5, 1), 20)))
        elif area:
            ans = _area_answer(bundle, area, depth, focus, now, q)
        elif house:
            ans = _house_answer(bundle, house)
        elif planet:
            ans = _planet_answer(bundle, planet, depth, now)
        elif focus == "varga" and context_topic not in AREAS:
            ans = _navamsa_answer(bundle)
        elif re.search(r"dasha|dasa|mahadasha|antardasha|sudasha|period|bhukti|running", q):
            ans = _dasha_answer(bundle, now)
            if re.search(r"everyday|simple|plain|mean", q):
                from . import guide
                ans["plain_answer"] = [{"heading": x["heading"], "points": [x["text"]]} for x in guide.dasha_simple(bundle)["cards"]] + ans.get("plain_answer", [])
        elif context_topic == T.TIMING_KEY:
            ans = _timing_answer(bundle, now)
        elif context_topic in AREAS and (focus != "all" or wants_time or depth == "teach" or re.search(r" why | more | explain | detail|technical|traditional|what kind|what type|which field|suit| this | that | it |elaborate|go on|continue", q)):
            ans = _area_answer(bundle, context_topic, "expert" if re.search(r" more | detail", q) else depth, focus, now, q)
        elif context_topic and context_topic.startswith("planet:") and re.search(r" why | more | explain | when |important|matter|this planet| role | it |technical|traditional", q):
            ans = _planet_answer(bundle, context_topic.split(":", 1)[1], depth, now)
        elif re.search(r"this planet|which planet is|planet important", q):
            ans = _clarify("Which planet do you mean?", "Name the planet, for example Saturn or Venus, and the answer will come from its place in your chart.",
                           ["Why is Saturn important in my chart?", "Tell me about Jupiter", "Which planets are strong for me?"])
        elif re.search(r"this interpretation|this reading|classical rule|two factors|technical interpretation|traditional interpretation", q):
            ans = _clarify("Which reading do you mean?", "Ask about an area of life first, for example career or marriage. A follow up question then refers to that reading.",
                           ["Tell me about my career", "Tell me about marriage", "Give me my full reading"])
        else:
            ans = _fallback()
        if re.search(r"guarantee|definitely|for sure|certain|will i definitely", q):
            ans["limitations"] = ["Nothing in a chart guarantees an event. Jyotisha speaks of tendencies and timing, and effort and circumstance remain decisive."] + ans["limitations"]

    ans["question"] = question
    ans["depth"] = depth
    ans["generated_by"] = GENERATED_BY
    return ans
