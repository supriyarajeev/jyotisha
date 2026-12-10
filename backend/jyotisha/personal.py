"""Plain, personal wording for the one interpretation of a chart.

The reasoning (lords, houses, dignity, aspects, divisional charts, yogas, periods) is done elsewhere and kept as evidence.
This module says what that evidence means for the person, in everyday words, without narrating placements.
Each life area asks its own questions of the chart. Nothing here is written by a language model.
"""
from __future__ import annotations

from datetime import datetime

from . import reading as R, synthesis
from .analysis import dignity_in_sign
from .dasha import running, upcoming
from .zodiac import RASHIS

RANK = {"weak": 0, "qualified": 1, "moderate": 2, "firm": 3}
SIGNS = [r[0] for r in RASHIS]

WAY = {1: "through your own initiative and the way you present yourself", 2: "through family, speech and what you build up materially",
       3: "through steady personal effort, communication and short journeys", 4: "close to home, through property, comfort and your roots",
       5: "through learning, creativity and the people you guide or raise", 6: "through service, daily routine and working through competition or difficulty",
       7: "through partnership, clients and dealings with other people", 8: "through change, research and periods that reshape your plans",
       9: "through teachers, belief, long journeys and good fortune", 10: "in public view, through work, responsibility and reputation",
       11: "through friends, networks and long held aims", 12: "away from familiar ground, through distant places, retreat or work behind the scenes"}
STYLE = {"Sun": "taking the lead and standing by your word", "Moon": "responding to people and circumstances with feeling and adaptability",
         "Mars": "acting decisively and meeting things head on", "Mercury": "thinking it through, comparing options and talking it over",
         "Jupiter": "taking the long view and leaning on principle and good counsel", "Venus": "seeking agreement, ease and what is pleasing",
         "Saturn": "patient, methodical work that builds slowly", "Rahu": "ambition and an unconventional route", "Ketu": "detachment and an inward focus"}
NATURAL = {"Sun": "confidence and a sense of direction", "Moon": "emotional intelligence and adaptability", "Mars": "drive and courage", "Mercury": "a quick, practical mind",
           "Jupiter": "good judgment and the support of mentors", "Venus": "charm and an instinct for harmony", "Saturn": "discipline and staying power",
           "Rahu": "ambition and ease with the unfamiliar", "Ketu": "detachment and insight"}
ASKS = {"Saturn": "progress tends to come in steps, with responsibility arriving before reward", "Mars": "there can be bursts of urgency or friction, so pacing yourself helps",
        "Sun": "pride or questions of authority can enter, so it helps to share the credit", "Rahu": "restlessness or sudden turns are possible, so a bold move is worth checking twice",
        "Ketu": "interest can come and go, so a steady routine helps", "Moon": "feelings can run high and change, so it helps not to decide in the moment",
        "Mercury": "attention can scatter, so it helps to finish one thing at a time", "Jupiter": "optimism can run ahead of the facts, so commitments are best kept realistic",
        "Venus": "comfort can win over effort, so it helps to set a clear standard"}
GIVES = {"Jupiter": "advice from a mentor or elder is worth seeking, and goodwill tends to be returned", "Venus": "cooperation and a pleasant manner smooth the way",
         "Mercury": "clear thinking and good conversation open doors", "Moon": "care from others, and your own sensitivity, work in your favour",
         "Sun": "confidence and backing from people in authority help", "Mars": "energy and a willingness to act carry you forward",
         "Saturn": "persistence pays, and what you build tends to last", "Rahu": "an unusual route can work well for you", "Ketu": "a lighter attachment to the outcome keeps you steady"}
ADVICE = {"Sun": "It favours taking responsibility and being visible, and it tests pride.", "Moon": "It favours care for home, health and close relationships, and moods need watching.",
          "Mars": "It favours action and effort, and it is a time to watch haste and conflict.", "Mercury": "It favours study, writing, trade and skill, and scattered attention is the thing to watch.",
          "Jupiter": "It favours learning, advice and growth, and overreach is the thing to watch.", "Venus": "It favours relationships, comfort and creative work, and indulgence is the thing to watch.",
          "Saturn": "Steady routine and patience are rewarded now, and shortcuts are not.", "Rahu": "It favours ambition and new territory, and it is a time to check facts before acting.",
          "Ketu": "It favours simplifying and inner work, and it is not a time to force outward results."}
CHAPTER = {1: "yourself, meaning your direction, your health and the way you meet the world", 2: "what you build and keep, meaning family ties, money and how you speak for yourself",
           3: "your own effort, meaning skills, courage, communication and brothers and sisters", 4: "your foundations, meaning home, mother, property and inner security",
           5: "learning and creating, meaning study, ideas, children and what you love doing", 6: "daily work and discipline, meaning service, competition, health habits and clearing problems",
           7: "other people, meaning partnership, agreements and public dealings", 8: "change and depth, meaning endings and beginnings, research and matters outside your control",
           9: "meaning and luck, which covers teachers, belief, higher study and long journeys", 10: "work and standing, meaning responsibility, visible results and reputation",
           11: "gains and circles, meaning income, friends, networks and long held aims", 12: "letting go and distance, meaning expenses, time away, foreign places and inner life"}
SETTLE = {1: "you are free to be yourself", 2: "family and finances feel secure", 3: "you have something of your own to work at", 4: "home is peaceful", 5: "you have room to create, learn or play",
          6: "you are useful and your days have order", 7: "you have a close companion", 8: "you have privacy and time to go deep", 9: "life feels meaningful and you have someone to learn from",
          10: "your work is going well and is seen", 11: "you are among friends and moving toward a goal", 12: "you have quiet and time to yourself"}
REL = {"firm": "a source of steady support", "moderate": "even and undramatic", "qualified": "close, though it may carry some weight or distance", "weak": "one that may have asked a lot of you, or involved distance"}
STAGE_WORDS = {"child": "childhood, so it shows mostly through home, family and early schooling", "teen": "your school years, so it shows mostly through study, friendships and growing independence",
               "young": "the years of finding your footing in study and work", "adult": "your main working and family years",
               "elder": "a time of life when consolidating and passing things on matter more than building"}
TASK = {"Saturn": "patience with slow, stepwise progress", "Mars": "pacing yourself", "Sun": "sharing the credit", "Rahu": "checking a bold move twice", "Ketu": "keeping a steady routine",
        "Moon": "not deciding in the heat of a feeling", "Mercury": "finishing one thing at a time", "Jupiter": "keeping commitments realistic", "Venus": "holding yourself to a clear standard"}
SPEND = {1: "yourself and your own projects", 6: "obligations, health and day to day demands", 8: "unplanned costs", 12: "travel, giving and things that leave little behind"}
LATER = {"marriage", "children"}                      # for someone under 18 these are themes for later life
EARLY = {"career", "wealth", "love"}                  # and these are read as direction, not present circumstance


def stage(age: float) -> str:
    return "child" if age < 13 else "teen" if age < 18 else "young" if age < 25 else "adult" if age < 60 else "elder"


def age_at(bundle: dict, now: datetime) -> float:
    return (now - datetime.fromisoformat(bundle["dasha"]["birth"])).days / 365.25


def _c(s: str) -> str:
    return s[0].upper() + s[1:] if s else s


def _k(c: dict, planet: str, target=None) -> dict:
    return synthesis.condition(c, planet, target)


def _lord(c: dict, house: int) -> dict:
    return _k(c, c["houses"][str(house)]["lord"], house)


def _varga_strength(bundle: dict, n: int, planet: str) -> int:
    """How a planet stands in one divisional chart. Zero when that chart is not available."""
    try:
        return dignity_in_sign(planet, bundle["vargas"][str(n)]["placements"][planet] - 1)["strength"]
    except (KeyError, TypeError):
        return 0


def _pick(v: str, firm: str, moderate: str, qualified: str, weak: str) -> str:
    return {"firm": firm, "moderate": moderate, "qualified": qualified, "weak": weak}[v]


# ---------------------------------------------------------------- the fifteen areas, each with its own questions

def _career(b, c, minor):
    from .consult import WORK_BY_PLANET
    L = _lord(c, 10)
    work = WORK_BY_PLANET[L["planet"]]
    if minor:
        a = f"It is early to speak of a career. The interests your chart points toward are {work}, and they are worth exploring as you grow."
    else:
        a = _pick(L["verdict"], f"Work is one of the dependable parts of your life, and it leans toward {work}.", f"Your working life is steady, and it leans toward {work}.",
                  f"You have real ability for {work}, though recognition tends to trail behind the effort.", f"Your path in work is likely to be an indirect one, and {work} is where your chart points.")
    obs = [f"You do your best work by {STYLE[L['planet']]}, and it tends to develop {WAY[L['house']]}."]
    sun, sat = _k(c, "Sun"), _k(c, "Saturn")
    if sun["verdict"] == "firm" or c["planets"]["Sun"]["house"] == 10 or c["planets"]["Mars"]["house"] == 10:
        obs.append("Taking charge suits you, and others are likely to hand you responsibility.")
    elif sat["verdict"] == "firm":
        obs.append("You earn trust slowly and keep it. Responsibility is more likely to come through staying power than through pushing forward.")
    else:
        obs.append("Authority is more likely to come to you through what you know than through seeking it.")
    d10 = _varga_strength(b, 10, L["planet"])
    if d10 >= 1:
        obs.append("The finer chart used for career agrees with this picture.")
    elif d10 < 0:
        obs.append("The finer chart used for career is more cautious, which points to a slower build.")
    p = ("For now this shows in the subjects and activities you return to without being asked." if minor else
         "Day to day, this can look like being relied on once people have seen how you work." if RANK[L["verdict"]] >= 2 else
         "Day to day, this can look like changing direction once or twice before the right fit appears.")
    return a, obs, p


def _wealth(b, c, minor):
    inc, sav, out = _lord(c, 11), _lord(c, 2), c["planets"][c["houses"]["12"]["lord"]]["house"]
    i, s = RANK[inc["verdict"]], RANK[sav["verdict"]]
    if i > s:
        a = "Earning comes more easily to you than keeping. Income is the stronger side of your finances, and holding on to it is the part that needs a plan."
    elif s > i:
        a = "You are better at keeping money than at bringing it in quickly. What you have tends to be looked after, and growth in income is the slower side."
    else:
        a = _pick(inc["verdict"], "Earning and saving are both well supported, which is a sound basis for financial stability.", "Earning and saving run at an even, unremarkable level, so results follow habits closely.",
                  "Both earning and saving have real potential that takes time to show.", "Money matters ask for discipline on both sides, earning and saving.")
    if minor:
        a = "This describes how you may come to handle money as an adult. " + a
    obs = [f"Income tends to reach you {WAY[inc['house']]}.", f"Money tends to go out on {SPEND.get(out, R.HOUSE_PLAIN[out])}, so that is the place to watch."]
    p = "In practice a simple rule, such as setting an amount aside before spending, suits this pattern better than relying on windfalls." if s <= i else "In practice you are likely to feel secure with a reserve in place, and to take fewer financial risks than those around you."
    return a, obs, p


def _marriage(b, c, minor):
    from .consult import PARTNER_BY_PLANET, SIGN_TRAITS
    L, h7 = _lord(c, 7), c["houses"]["7"]
    a = _pick(L["verdict"], "Partnership is a steadying part of your life. A bond, once made, tends to last.", "Partnership runs on an even footing for you, without built in drama.",
              "You are capable of deep commitment, though the relationship may take time to settle or ask for adjustment.", "Partnership asks for patience from you, and tends to reward a late or carefully considered choice.")
    if minor:
        a = "This is a theme for later in life and not a present concern. " + a
    obs = [f"The partner your chart describes is {SIGN_TRAITS[h7['sign']]}."]
    for o in h7["occupants"][:1]:
        obs.append(f"There is also the picture of {PARTNER_BY_PLANET[o]}.")
    nav = c["planets"][L["planet"]]["navamsa_dignity"]["strength"]
    if nav >= 1:
        obs.append("The deeper chart read for marriage supports this, which points to a bond that improves with time.")
    elif nav < 0:
        obs.append("The deeper chart read for marriage asks for more patience than the surface suggests.")
    p = f"In everyday terms, a partnership works best for you when it is approached by {STYLE[L['planet']]}."
    return a, obs, p


def _love(b, c, minor):
    L, ven = _lord(c, 5), _k(c, "Venus")
    a = _pick(ven["verdict"], "You express affection easily and tend to attract it in return.", "Affection is steady in your life, shown more in actions than in display.",
              "You feel deeply but may not show it readily, or may put another person's wishes ahead of your own.", "Romance may ask for patience, and closeness tends to grow slowly.")
    if minor:
        a = "This is about how you form attachments as you grow. " + a
    obs = [f"Closeness tends to enter your life {WAY[L['house']]}."]
    if RANK[_lord(c, 7)["verdict"]] - RANK[L["verdict"]] >= 2:
        obs.append("Commitment looks stronger than courtship in your chart, so a relationship may improve once it is settled.")
    elif RANK[L["verdict"]] - RANK[_lord(c, 7)["verdict"]] >= 2:
        obs.append("Courtship looks easier than commitment in your chart, so the step from one to the other deserves care.")
    p = "In everyday terms, you are likely to value being understood over being impressed." if ven["verdict"] in ("qualified", "weak") else "In everyday terms, warmth comes naturally to you, and people tend to feel at ease in your company."
    return a, obs, p


def _children(b, c, minor):
    L, jup = _lord(c, 5), _k(c, "Jupiter")
    a = _pick(jup["verdict"], "Guiding and raising the young is a well supported part of your chart.", "Matters of children are on an even footing in your chart.",
              "The bond with children is real, though it may come with added responsibility or a wait.", "This is an area where patience is asked for, and where care counts for more than plans.")
    if minor:
        a = "This is a theme for much later in life. " + a
    obs = [f"Your connection with children, or with younger people you guide, tends to form {WAY[L['house']]}."]
    p = "In everyday terms this also covers teaching, mentoring and creative projects, which draw on the same part of the chart."
    return a, obs, p


def _education(b, c, minor):
    mer, high, early = _k(c, "Mercury"), _lord(c, 9), _lord(c, 4)
    a = _pick(mer["verdict"], "Quick understanding and concentration are natural strengths.", "You learn at a steady pace and keep what you learn.",
              "You grasp things quickly, though what you know may be slow to show in results on paper.", "Concentration may come in waves, so structure and repetition help you more than last minute effort.")
    obs = [f"You are likely to learn best {WAY[mer['house']]}."]
    obs.append(_pick(high["verdict"], "Advanced study is well supported, and a good teacher makes a marked difference to you.", "Advanced study is open to you and follows from steady work.",
                     "Advanced study is possible, and may come later or by a less direct route.", "Advanced study may take persistence, and practical learning may suit you better than long formal courses."))
    if early["place"] == "difficult":
        obs.append("Early schooling may include a change of place, course or direction.")
    p = f"In everyday terms, you study best by {STYLE[c['houses']['5']['lord']]}."
    return a, obs, p


def _health(b, c, minor):
    L = _lord(c, 1)
    strain = c["planets"][c["houses"]["6"]["lord"]]["house"]
    a = _pick(L["verdict"], "Your basic constitution is sound, and you tend to recover well.", "Your vitality is steady, neither fragile nor exceptional.",
              "Your stamina is good, though it can dip when you are overextended, so pacing matters.", "Your energy is something to look after deliberately, with regular rest and routine.")
    obs = [f"Strain tends to build around {R.HOUSE_PLAIN[strain]}, so that is where rest and routine matter most."]
    sun = _k(c, "Sun")
    if sun["verdict"] in ("firm", "moderate") and L["verdict"] in ("qualified", "weak"):
        obs.append("Your underlying vitality is better than your day to day energy may suggest.")
    p = f"In everyday terms, looking after yourself works best when it is done by {STYLE[L['planet']]}. This is a traditional reading of vitality and not medical advice."
    return a, obs, p


def _home(b, c, minor):
    L = _lord(c, 4)
    moving = L["house"] in (3, 8, 9, 12) or any(n in c["houses"]["4"]["occupants"] for n in ("Rahu", "Ketu", "Saturn"))
    a = _pick(L["verdict"], "Home is a settled and supportive part of your life.", "Home life is steady, without strong pulls either way.",
              "A good home is within reach, though it may take time or more than one attempt to get it as you want it.", "Feeling settled may take effort, and your sense of home may come more from people than from a place.")
    obs = ["Moves, or living away from where you grew up, are a natural part of this pattern." if moving else "You are likely to stay rooted, and property tends to be held for the long term."]
    mars = _k(c, "Mars")
    if not minor:
        obs.append(_pick(mars["verdict"], "Owning property is well supported.", "Owning property is achievable through ordinary steady means.", "Property is possible, and tends to come later or with complications to sort out.",
                         "Property matters ask for caution and careful paperwork."))
    p = f"In everyday terms, your sense of home is shaped {WAY[L['house']]}."
    return a, obs, p


def _parents(b, c, minor):
    mo, fa = _k(c, "Moon"), _k(c, "Sun")
    a = f"Your relationship with your mother is {REL[mo['verdict']]}. Your relationship with your father is {REL[fa['verdict']]}."
    obs = []
    if mo["verdict"] != fa["verdict"]:
        obs.append("The two relationships are not alike in your chart, and each is best understood on its own terms.")
    L4, L9 = _lord(c, 4), _lord(c, 9)
    if RANK[L4["verdict"]] >= 2 and RANK[L9["verdict"]] >= 2:
        obs.append("Family as a whole is a base you can rely on.")
    elif RANK[L4["verdict"]] <= 1 and RANK[L9["verdict"]] <= 1:
        obs.append("You may have become self reliant early, and family ties may need tending to stay close.")
    p = "In everyday terms, guidance tends to reach you from one parent and comfort from the other."
    return a, obs, p


def _courage(b, c, minor):
    mars, L = _k(c, "Mars"), _lord(c, 3)
    a = _pick(mars["verdict"], "You act readily and follow through.", "Your initiative is steady. You start what you can finish.",
              "You have plenty of drive, though it may be spent in bursts or held back until you are sure.", "Starting things on your own may not come easily, and encouragement makes a real difference to you.")
    obs = [f"Your initiative shows most {WAY[mars['house']]}.", f"Your relationship with brothers and sisters is {REL[L['verdict']]}."]
    p = "In everyday terms, small regular efforts serve you better than one large push." if mars["verdict"] in ("qualified", "weak") else "In everyday terms, you are often the one who makes the first move."
    return a, obs, p


def _friends(b, c, minor):
    L = _lord(c, 11)
    a = _pick(L["verdict"], "Friends and wider circles are a real asset in your life.", "Your social world is steady, with a few lasting ties.",
              "You have useful connections, though help from them may come late or with something expected in return.", "You may rely more on yourself than on a network, and trust is given carefully.")
    obs = [f"Your circle tends to form {WAY[L['house']]}."]
    p = "In everyday terms, what you hope for is most often reached with other people's help." if RANK[L["verdict"]] >= 2 else "In everyday terms, a small circle you can count on suits you better than a wide one."
    return a, obs, p


def _fortune(b, c, minor):
    L, jup = _lord(c, 9), _k(c, "Jupiter")
    a = _pick(L["verdict"], "Things tend to fall into place for you more often than not.", "Your luck is ordinary and even, so results track effort.",
              "Good fortune is present in your chart, though it tends to arrive late or after a detour.", "You are likely to rely more on effort than on luck, and to value what you earn the hard way.")
    obs = [f"Opportunity tends to reach you {WAY[L['house']]}."]
    obs.append("A teacher, mentor or guiding belief plays a helpful part in your life." if RANK[jup["verdict"]] >= 2 else "Guidance may have to be sought out, and your own experience becomes your teacher.")
    p = "In everyday terms, saying yes to learning and travel tends to open doors for you."
    return a, obs, p


def _obstacles(b, c, minor):
    L6, L8, me = _lord(c, 6), _lord(c, 8), _lord(c, 1)
    a = _pick(me["verdict"], "You recover from setbacks quickly.", "You recover from setbacks steadily.", "You recover from setbacks, though it can take time, and you come out more capable.",
              "Setbacks can weigh on you, so support and rest are worth arranging early.")
    obs = [f"Difficulties in your life tend to arise {WAY[L6['house']]}."]
    if L8["place"] == "difficult" or L6["place"] == "difficult":
        obs.append("One difficulty often cancels another in your chart, so problems have a way of resolving themselves if you hold steady.")
    p = "In everyday terms, routine and early attention to small problems protect you better than dramatic fixes."
    return a, obs, p


def _foreign(b, c, minor):
    L12, rahu = _lord(c, 12), c["planets"]["Rahu"]["house"]
    settle = L12["house"] in (1, 4, 7, 9, 10, 12) or c["planets"][c["houses"]["4"]["lord"]]["house"] == 12
    a = ("Living far from where you were born for a long stretch, and not only travelling, fits your chart." if settle
         else "Travel is more likely in your chart than settling permanently far from home.")
    obs = [f"Contact with distant places and unfamiliar cultures tends to come {WAY[rahu]}."]
    p = "In everyday terms, time away tends to change your outlook more than your address." if not settle else "In everyday terms, you adapt to new surroundings more readily than most."
    return a, obs, p


def _spirituality(b, c, minor):
    ketu, L9 = c["planets"]["Ketu"]["house"], _lord(c, 9)
    jup = _k(c, "Jupiter")
    a = _pick(jup["verdict"], "An inner life comes naturally to you, and faith or philosophy is a real support.", "Your inner life is steady and private.",
              "Your inner life deepens with age, often after a period of questioning.", "Belief may not come ready made to you. What you hold, you have worked out for yourself.")
    obs = [f"The pull inward is felt most around {R.HOUSE_PLAIN[ketu]}, where you may care less about outward results than other people expect."]
    p = f"In everyday terms, the practice that suits you is one built on {STYLE[L9['planet']]}."
    return a, obs, p


AREA_FN = {"career": _career, "wealth": _wealth, "marriage": _marriage, "love": _love, "children": _children, "education": _education, "health": _health, "home": _home,
           "parents": _parents, "courage": _courage, "friends": _friends, "fortune": _fortune, "obstacles": _obstacles, "foreign": _foreign, "spirituality": _spirituality}


def _planet_of(sentence: str):
    for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        if sentence.startswith((p, "The " + p)):
            return p
    return None


def area(bundle: dict, key: str, syn: dict, r: dict, yoga_names: dict, themes: dict, now: datetime, age: float) -> dict:
    """One life area in personal terms. Assessment, what is distinctive, strengths, challenges, everyday life, timing and a takeaway."""
    from .consult import _date
    c = bundle["analysis"]
    minor = age < 18
    noun = synthesis.NOUN[key]
    assessment, observations, practical = AREA_FN[key](bundle, c, minor)
    strengths, challenges, asset, task = [], [], None, None
    lead = syn["lords"][0]
    if lead["verdict"] == "firm":
        strengths.append(f"A dependable base. What you put into {noun} tends to come back.")
        asset = "a dependable base"
    for k in syn["karakas"]:
        if k["verdict"] == "firm":
            strengths.append(f"You bring {NATURAL[k['planet']]} to this part of life.")
            asset = asset or NATURAL[k["planet"]]
    for s in syn["influence_for"]:
        p = _planet_of(s)
        if p:
            strengths.append(_c(f"in {noun}, {GIVES[p]}."))
            asset = asset or NATURAL[p]
    for rid in syn["yogas_for"]:
        strengths.append(f"A recognised combination for {themes.get(rid, 'support')} adds to this area. It is described in the Yogas section, as {yoga_names.get(rid, 'a yoga')}.")
    if lead["verdict"] == "weak":
        challenges.append("Results here tend to follow sustained effort and seldom come quickly.")
        task = "patience, because results come slowly"
    elif lead["verdict"] == "qualified":
        challenges.append("Results can be slower to show, or less visible, than your effort deserves." if lead["place"] == "well" else f"What {noun} gives tends to come by a longer road, often after a change of plan.")
        task = "staying with it until the results show"
    for s in syn["influence_against"]:
        p = _planet_of(s)
        if p:
            challenges.append(_c(f"in {noun}, {ASKS[p]}."))
            task = task or TASK[p]
    for k in syn["karakas"]:
        if k["verdict"] == "weak" and len(challenges) < 3:
            challenges.append("Ease here is something you build up over time. It is not handed to you.")
            task = task or "building confidence over time"
    strengths, challenges = list(dict.fromkeys(strengths))[:3], list(dict.fromkeys(challenges))[:3]

    timing = []
    if minor and key in LATER:
        timing.append("This belongs to later life, so no timing is given at this stage.")
    else:
        run = running(bundle["dasha"], now)
        if run and r["active_now"]:
            live = next((run[lvl] for lvl in ("antardasha", "mahadasha") if run[lvl]["lord"] in r["relevant_planets"]), run["antardasha"])
            timing.append(f"Your current period brings this area forward, until {_date(live['end'])}.")
        nxt = next((u for u in upcoming(bundle["dasha"], now, 8.0) if not u["is_current"] and u["antardasha"] in r["relevant_planets"]), None)
        if nxt:
            timing.append(f"It comes {'forward again' if timing else 'into focus'} from {_date(nxt['start'])} to {_date(nxt['end'])}, in the {nxt['antardasha']} sub period of your {nxt['mahadasha']} chapter.")

    if minor and key in LATER:
        take = "Nothing here needs attention now. It describes a pattern for later life."
    elif asset and task:
        take = f"Your main asset in {noun} is {asset}. The thing to work on is {task}."
    elif asset:
        take = f"Your main asset in {noun} is {asset}, and nothing in the chart presses hard against it."
    elif task:
        take = f"In {noun}, the thing to work on is {task}. Steady effort counts for more here than talent or luck."
    else:
        take = f"{_c(noun)} follows the effort you give it. The chart neither lifts it nor holds it back."
    return {"assessment": assessment, "interpretation": [assessment] + observations, "strengths": strengths, "challenges": challenges, "everyday": [practical],
            "timing": timing, "overall": take, "stage": stage(age)}


# ---------------------------------------------------------------- the running periods as a chapter of life

def periods(bundle: dict, areas: dict, yogas: dict, now: datetime, age: float) -> dict:
    from .consult import _date
    c = bundle["analysis"]
    run = running(bundle["dasha"], now)
    if not run:
        return {"title": "Your current and upcoming life periods", "sections": [], "timeline": None, "summary": []}
    md, ad = run["mahadasha"], run["antardasha"]
    km, ka = _k(c, md["lord"]), _k(c, ad["lord"])
    major = [f"Until {_date(md['end'])}, the broad chapter of your life is about {CHAPTER[km['house']]}.",
             _pick(km["verdict"], "It is a chapter that tends to reward what you put into it.", "It is a steady chapter, more about building than about sudden change.",
                   "It gives results, though they tend to come with conditions or after a wait.", "It asks for patience, and is better used for groundwork than for forcing outcomes."),
             f"At {int(age)}, it falls in {STAGE_WORDS[stage(age)]}."]
    if ad["lord"] == md["lord"]:
        sub = [f"Until {_date(ad['end'])} you are in the opening stretch of this chapter, when its themes are at their plainest."]
        combo = ["The opening stretch sets the tone for the years that follow, so habits formed now tend to last."]
    else:
        sub = [f"Within it, until {_date(ad['end'])}, the nearer emphasis is on {CHAPTER[ka['house']]}.", ADVICE[ad["lord"]]]
        d = (ka["house"] - km["house"]) % 12 + 1
        combo = ["These two emphases do not sit easily together, so this stretch can feel like effort in two directions at once. Choosing one priority helps." if d in (6, 8, 12)
                 else "The two emphases support each other, so effort in one tends to help the other." if d in (1, 4, 5, 7, 9, 10)
                 else "The two emphases run side by side without much friction."]
    live = [e["name"] for e in yogas["established"] if md["lord"] in e["planets"] or ad["lord"] in e["planets"]]
    if live:
        combo.append(f"This period also brings forward {synthesis._join(live)}, {'a combination' if len(live) == 1 else 'combinations'} described in the Yogas section.")
    minor = age < 18
    focus = [a["label"] for a in areas.values() if a["active_now"] and not (minor and a["key"] in LATER | EARLY)][:3]
    attention = ([f"The parts of life most in play now are {synthesis._join(focus)}."] if focus else []) + [ADVICE[md["lord"]] if ad["lord"] == md["lord"] else
                 _pick(ka["verdict"], "The nearer influence is well placed in your chart, so this is a good stretch to act on plans.", "The nearer influence is in ordinary condition, so expect steady and unremarkable progress.",
                       "The nearer influence works with some conditions attached, so allow extra time for results.", "The nearer influence is under strain in your chart, so keep plans modest and look after the basics.")]
    ahead = []
    nxt = next((u for u in upcoming(bundle["dasha"], now, 25.0) if not u["is_current"]), None)
    if nxt:
        ahead.append(f"From {_date(nxt['start'])}, the nearer emphasis moves to {CHAPTER[c['planets'][nxt['antardasha']]['house']]}.")
    mds = bundle["dasha"]["mahadashas"]
    i = next((n for n, m in enumerate(mds) if m["lord"] == md["lord"] and m["start"] == md["start"]), None)
    after = mds[i + 1] if i is not None and i + 1 < len(mds) else None
    if after:
        ahead.append(f"The next major chapter begins on {_date(after['start'])} and turns to {CHAPTER[c['planets'][after['lord']]['house']]}.")
    cur = mds[i] if i is not None else None
    timeline = {"start": md["start"], "end": md["end"], "lord": md["lord"], "now": now.isoformat(), "next": after["lord"] if after else None,
                "parts": [{"lord": a["lord"], "start": a["start"], "end": a["end"], "current": a["lord"] == ad["lord"] and a["start"] == ad["start"]} for a in (cur or {}).get("antardashas", [])]}
    summary = [f"You are in a chapter of life centred on {CHAPTER[km['house']].split(', ')[0]}, which runs until {_date(md['end'])}."
               + ("" if ad["lord"] == md["lord"] else f" For now, until {_date(ad['end'])}, the accent within it falls on {CHAPTER[ka['house']].split(', ')[0]}."),
               f"At {int(age)}, this falls in {STAGE_WORDS[stage(age)]}."]
    return {"title": "Your current and upcoming life periods", "timeline": timeline, "summary": summary,
            "sections": [{"heading": "Your current major period", "points": major}, {"heading": "Your current sub period", "points": sub},
                         {"heading": "What this combination means", "points": combo}, {"heading": "What to pay attention to", "points": attention},
                         {"heading": "Upcoming transition", "points": ahead}]}


# ---------------------------------------------------------------- the whole horoscope

def overview(bundle: dict, areas: dict, yogas: dict, per: dict, order: list) -> dict:
    from .consult import SIGN_TRAITS
    c = bundle["analysis"]
    ll = _lord(c, 1)
    moon = c["planets"]["Moon"]
    nature = [f"You come across as {SIGN_TRAITS[c['lagna']['sign']]}. Much of your energy goes into life {WAY[ll['house']]}.",
              (f"Your inner nature matches the face you show, and you feel most settled when {SETTLE[moon['house']]}." if moon["sign"] == c["lagna"]["sign"]
               else f"Inwardly you are {SIGN_TRAITS[moon['sign']]}, and you feel most settled when {SETTLE[moon['house']]}.")]
    extra = _pick(ll["verdict"], "You have a sound base to build on. What you start, you can usually carry.", "", "A recurring pattern in your life is ability that takes time to be recognised.",
                  "You may need to look after your energy and sense of direction more deliberately than most people.")
    if extra:
        nature.append(extra)
    ranked = sorted(areas.values(), key=lambda a: (order.index(a["category"]), list(areas).index(a["key"])))
    minor = any(a["stage"] in ("child", "teen") for a in areas.values())
    if minor:                                             # for a young person, present life comes before themes that belong to adulthood
        ranked = [a for a in ranked if a["key"] not in LATER | EARLY] 
    best = [a for a in ranked if a["category"] in order[:2] and a["strengths"]][:3]
    hard = [a for a in reversed(ranked) if a["category"] == order[3] and a["challenges"]][:2] or [a for a in reversed(ranked) if a["category"] == order[2] and a["challenges"]][:2]
    strengths = [f"{a['label']}. " + " ".join(a["strengths"][:2]) for a in best] or ["No single part of your chart stands far above the rest. Your strengths are spread evenly, which makes for balance more than for one outstanding gift."]
    effort = [f"{a['label']}. " + " ".join(a["challenges"][:2]) for a in hard] or ["Nothing in your chart stands out as a heavy burden. The demands are ordinary ones."]
    est = yogas["established"]
    if est and est[0]["tier"] != "weakened":
        e = est[0]
        distinct = [f"The most distinctive feature of your chart is {e['name']}. {e['traditional']}", e["in_life"][0], f"Its expression in your life is likely to be {e['expression']}."]
    else:
        crowd = max(range(1, 13), key=lambda h: len(c["houses"][str(h)]["occupants"]))
        n = len(c["houses"][str(crowd)]["occupants"])
        distinct = ([f"Several planets gather in one part of your chart, the part concerned with {R.HOUSE_PLAIN[crowd]}. Much of your life story runs through it, for better and for worse."] if n >= 3
                    else [f"What stands out is how much of your chart points {WAY[ll['house']].replace('through ', 'toward ', 1) if WAY[ll['house']].startswith('through ') else WAY[ll['house']]}. That is where your efforts tend to count most."])
        if est:
            distinct.append(f"{est[0]['name']} is present, though its effect is held back, so it is not a main driver.")
    chapter = per.get("summary") or []
    sections = [{"heading": "Your overall nature", "points": nature}, {"heading": "Your natural strengths", "points": strengths},
                {"heading": "What may require greater effort", "points": effort}, {"heading": "What makes your chart distinctive", "points": distinct},
                {"heading": "Your current life chapter", "points": chapter}]
    return {"title": "Understanding your horoscope", "sections": sections, "points": [p for s in sections for p in s["points"]],
            "strongest": [a["key"] for a in best], "demanding": [a["key"] for a in hard]}


# ---------------------------------------------------------------- one planet

def planet(bundle: dict, name: str, yogas: dict, now: datetime) -> str:
    """What one planet means in this person's life, before any placement detail."""
    from .consult import _date
    c = bundle["analysis"]
    if name not in c["planets"]:
        return ""
    e, k = c["planets"][name], _k(c, name)
    owns = list(e.get("owns_houses") or [])
    out = [f"{synthesis._n(name, True)} stands for {R.STANDS_FOR[name]}."]
    if owns:
        out.append(f"In your chart it also looks after {R.houses_plain(owns)}, so those parts of your life tend to move together.")
    out.append(f"Its influence reaches you {WAY[e['house']]}.")
    out.append(_pick(k["verdict"], "It is one of the planets you can lean on. What it governs tends to go well with ordinary effort.", "It is in average condition, so what it governs follows the effort you give it.",
                     "It gives its results with conditions attached, often later or less visibly than you would like.", "It is one of the more demanding planets in your chart. What it governs asks for patience."))
    mine = [y["name"] for y in yogas["established"] if name in y["planets"]]
    if mine:
        out.append(f"It takes part in {synthesis._join(mine)}, so its periods matter more than most.")
    run = running(bundle["dasha"], now)
    if run:
        lvl = next((w for w, key in (("major period", "mahadasha"), ("sub period", "antardasha")) if run[key]["lord"] == name), None)
        if lvl:
            key = "mahadasha" if lvl == "major period" else "antardasha"
            out.append(f"You are in its {lvl} now, until {_date(run[key]['end'])}, so its themes are active.")
    return " ".join(out)
