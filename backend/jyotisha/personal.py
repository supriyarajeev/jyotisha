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
CONTEXT = {"career": "At work", "wealth": "With money", "marriage": "In a marriage", "love": "In close relationships", "children": "With children", "education": "In study",
           "health": "With your health", "home": "At home", "parents": "With your parents", "courage": "When you act on your own", "friends": "Among friends",
           "fortune": "When an opportunity comes", "obstacles": "When things go wrong", "foreign": "Away from home", "spirituality": "In your inner life"}
# What a well placed, a delayed and a strained area look like in ordinary life. One line each, written for that area alone.
SOLID = {"career": "Once you commit to a line of work you tend to stay in demand, and more is handed to you over time.",
         "wealth": "Money you earn tends to stay earned. You are unlikely to face long stretches without income.",
         "marriage": "You are someone a partner can count on, and you are likely to choose a partner who can be counted on too.",
         "love": "People know where they stand with you, which makes closeness easier to build.",
         "children": "Younger people tend to trust you and respond to your guidance.",
         "education": "What you study, you keep. Effort in learning shows up in results without much delay.",
         "health": "You bounce back from illness or tiredness faster than most, and your energy is reliable from day to day.",
         "home": "Wherever you live tends to become a real home, a place you can rest and return to.",
         "parents": "You could count on your family when it mattered, and that security stays with you.",
         "courage": "When something needs doing you get on with it, and you finish what you begin.",
         "friends": "Friends turn up for you, and useful introductions tend to come through people you already know.",
         "fortune": "Timing is often on your side. Doors tend to open about when you need them.",
         "obstacles": "Problems that would stall other people tend to get solved in your hands.",
         "foreign": "You settle quickly in unfamiliar places and are at ease with people unlike yourself.",
         "spirituality": "You have something steady to fall back on inside, whether you call it faith, principle or perspective."}
SLOW = {"career": "You may do good work for some time before the title, pay or credit catches up with it.",
        "wealth": "Money comes, though often later than expected, or it is tied up for a while before you can use it.",
        "marriage": "A relationship may take time to find its footing, and is likely to be better in its later years than its first.",
        "love": "You may care for someone for a while before it is said or returned.",
        "children": "The rewards of raising or guiding the young tend to come later, after a demanding start.",
        "education": "You may understand a subject well before your marks show it, or return to study after a break.",
        "health": "Your stamina is real, but it runs down if you ignore rest, and takes a while to rebuild.",
        "home": "It may take a move or two, or a long wait, before a place feels properly yours.",
        "parents": "Support from family was there, though it may have come with conditions or from a distance.",
        "courage": "You may hesitate before acting, then act well. Confidence grows with each thing you see through.",
        "friends": "Friendships take time to deepen, and help from your circle tends to arrive late.",
        "fortune": "Opportunities tend to come after you have nearly stopped expecting them, or by a route you did not plan.",
        "obstacles": "Difficulties take time to clear, and you usually come out of them knowing more than you did.",
        "foreign": "Plans involving distant places may be delayed or change shape before they happen.",
        "spirituality": "Quiet time may be hard to protect, and it is usually the first thing you give up when life gets busy."}
HARD = {"career": "Work may involve false starts or roles that do not fit, so it is worth choosing for the long run and not for quick reward.",
        "wealth": "Income may be uneven, so a reserve and modest fixed costs matter more for you than for most.",
        "marriage": "Partnership is unlikely to be effortless for you. Choosing late and choosing carefully both help.",
        "love": "Letting someone close may not come easily, and disappointment is felt hard, so trust is best built slowly.",
        "children": "This part of life may ask a great deal of patience from you.",
        "education": "Formal study may feel like an uphill road. Practical learning, good teachers and repetition serve you better than pressure.",
        "health": "Your energy has limits you need to respect. Regular sleep, food and rest are not optional for you.",
        "home": "You may not feel fully settled where you live, and your sense of home may come more from people than from a place.",
        "parents": "You may have had to rely on yourself early, and family ties may need deliberate care to stay close.",
        "courage": "Taking the first step alone may be hard for you, and encouragement from one trusted person makes a real difference.",
        "friends": "You may have few people you fully trust, and are better served by depth than by a wide circle.",
        "fortune": "Little is handed to you. What you have, you have earned, and you tend to value it accordingly.",
        "obstacles": "Setbacks can pile up and wear you down, so asking for help early is a strength and not a weakness.",
        "foreign": "Time far from home may be tiring or costly for you, so it is worth planning carefully.",
        "spirituality": "Ready made answers may not satisfy you. What you believe, you will have worked out for yourself."}
KETU_IN = {1: "You may care less about image and personal ambition than people expect of you.", 2: "You may care less about money and possessions than those around you.",
           3: "You may feel little need to compete or to prove your courage.", 4: "You may feel less tied to one home or home town than most people.",
           5: "You may enjoy learning and creating for their own sake, with little interest in applause.", 6: "You may shrug off rivalry and small daily irritations that bother other people.",
           7: "You may need more space within a partnership than most, and dislike being defined by it.", 8: "You may be unusually calm about change, endings and the unknown.",
           9: "You may question received belief early and look for your own.", 10: "You may care less about status and titles than your ability would justify.",
           11: "You may be indifferent to popularity and to keeping up with a wide circle.", 12: "You may be naturally drawn to solitude, reflection or retreat."}
APTITUDE = {"Sun": "leading, organising and taking responsibility", "Moon": "looking after people and reading what they need", "Mars": "building, fixing, competing and physical or technical challenges",
            "Mercury": "words, numbers, analysis and explaining things", "Jupiter": "teaching, advising and seeing the larger picture", "Venus": "design, the arts and making things pleasing",
            "Saturn": "long, structured tasks that reward patience and precision"}
CHAPTER_YOUNG = {1: "growing into yourself, meaning confidence, health and a sense of who you are", 2: "family life and finding your voice, meaning how you speak up and what you value",
                 3: "skills and courage, meaning hobbies, sport, writing and brothers and sisters", 4: "home and security, meaning family life, your mother and feeling settled",
                 5: "learning and creativity, meaning school subjects you enjoy, ideas and play", 6: "effort and routine, meaning study habits, health habits and handling competition",
                 7: "friendships and getting along with others, one to one", 8: "change, meaning moves, new schools or events that make you grow up faster",
                 9: "teachers and wider horizons, meaning mentors, travel and big questions", 10: "responsibility and being noticed, meaning achievements at school and in activities",
                 11: "friends and goals, meaning your circle, teams and things you are working toward", 12: "quiet time and imagination, meaning rest, time away and your inner world"}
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


# ---------------------------------------------------------------- patterns of the whole chart

ELEMENT = {0: "You tend to act first and work out the details as you go. Waiting is harder for you than doing.",
           1: "You trust what is practical and proven, and you like something solid under your feet before you commit.",
           2: "You live a good deal in ideas and conversation. Talking a thing through is how you find out what you think.",
           3: "You read moods quickly and feel things strongly. How a person or a place feels to you counts for more than the argument for it."}
MODE = {0: "You like to set things in motion, and can lose interest once they are running smoothly.", 1: "Once you have decided, you hold your course, and it takes real evidence to change your mind.",
        2: "You adapt easily and can see both sides, which makes deciding the hard part."}


def patterns(c: dict) -> list[dict]:
    """Traits that several independent factors agree on. Each carries the evidence it rests on, which is kept for the reasoning and not printed in the reading."""
    P = c["planets"]
    sign = lambda name: SIGNS.index(P[name]["sign"])
    lag, ll = SIGNS.index(c["lagna"]["sign"]), _lord(c, 1)
    v = lambda name: _k(c, name)["verdict"]
    out = []
    weight = {}
    for idx, w in [(lag, 2), (sign("Moon"), 2), (sign("Sun"), 1), (sign(ll["planet"]), 1)] + [(sign(n), 0.5) for n in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")]:
        weight[idx % 4] = weight.get(idx % 4, 0) + w
    top = max(weight, key=weight.get)
    if weight[top] / sum(weight.values()) >= 0.42:
        out.append({"text": ELEMENT[top], "evidence": f"{['Fire', 'Earth', 'Air', 'Water'][top]} signs hold {weight[top]:g} of {sum(weight.values()):g} weighted points (rising sign and Moon counted double)."})
    if lag % 3 == sign("Moon") % 3:
        out.append({"text": MODE[lag % 3], "evidence": f"The rising sign and the Moon sign are both {['movable', 'fixed', 'dual'][lag % 3]} signs."})
    mars, sat, moon, l4 = v("Mars"), v("Saturn"), v("Moon"), _lord(c, 4)["verdict"]
    kendra = sum(1 for n in P if P[n]["house"] in (1, 4, 7, 10))
    hidden = sum(1 for n in P if P[n]["house"] in (6, 8, 12))
    rules = [
        ((P["Moon"]["house"] in (2, 4) or sign("Moon") % 4 in (1, 3)) and mars in ("qualified", "weak") and (RANK[l4] >= 2 or RANK[sat] >= 2),
         "You tend to need security before you take a risk. With a settled base behind you, you are capable of more boldness than you first show.",
         "Moon placed or signed for security, Mars under some restraint, and a sound 4th lord or Saturn."),
        (ll["house"] in (1, 3, 10, 11) and RANK[moon] >= 2 and RANK[l4] >= 2,
         "You are independent by temperament, and you still draw real strength from family. Going your own way and knowing home is there both matter to you.",
         "Rising sign ruler in a house of self direction, with the Moon and the 4th lord both sound."),
        (RANK[mars] >= 2 and (sat in ("qualified", "weak") or ll["verdict"] == "qualified"),
         "You respond quickly when something needs doing, and you need longer than most to turn a good start into a settled result. Finishing is the skill to practise.",
         "Mars sound, with Saturn or the rising sign ruler qualified."),
        ((P["Mercury"]["house"] in (3, 8, 9, 12) or "Rahu" in P["Mercury"]["conjunct"] or _lord(c, 5)["house"] in (8, 9, 12)) and (RANK[_lord(c, 9)["verdict"]] >= 2 or RANK[v("Jupiter")] >= 2),
         "You learn by exploring and by experience more than by being told. A subject comes alive for you when you can investigate it yourself.",
         "Mercury or the 5th lord in a house of search, with a sound 9th lord or Jupiter."),
        (ll["verdict"] == "firm" and sat == "firm", "You are steadier than most under pressure, and people come to rely on that.", "Rising sign ruler and Saturn both in sound condition."),
        (moon in ("qualified", "weak") and any(n in P["Moon"]["conjunct"] + P["Moon"]["aspected_by"] for n in ("Saturn", "Rahu", "Ketu")),
         "Your mind works hard, and worry can run ahead of the facts. Routine, sleep and a few trusted people do more for you than reassurance.",
         "Moon under strain and touched by Saturn or a node."),
        (kendra >= 4, "Much of your life is lived in the open, among people and commitments. You are unlikely to stay in the background for long.", f"{kendra} of 9 planets in the four angular houses."),
        (hidden >= 4, "A good deal of your effort happens out of sight, in preparation, problem solving or work other people do not see. Getting it right matters more to you than being seen to.",
         f"{hidden} of 9 planets in the 6th, 8th and 12th houses."),
    ]
    out += [{"text": t, "evidence": e} for ok, t, e in rules if ok]
    return out[:4]


# ---------------------------------------------------------------- the fifteen areas, each with its own questions

def _career(b, c, minor):
    from .consult import WORK_BY_PLANET
    L = _lord(c, 10)
    apt = APTITUDE[L["planet"]]
    d10 = _varga_strength(b, 10, L["planet"])
    if minor:                                             # at this age the question is aptitude and interest, not occupation
        a = f"Your aptitudes lean toward {apt}."
        obs = [f"You tend to do well by {STYLE[L['planet']]}, and you are likely to enjoy activities that let you work that way."]
    else:
        a = _pick(L["verdict"], f"Work is one of the dependable parts of your life. Your aptitude is for {apt}.", f"Your working life is steady. Your aptitude is for {apt}.",
                  f"You have real ability for {apt}, though recognition tends to trail behind the effort.", f"Your path in work is likely to be an indirect one. Your aptitude is for {apt}.")
        obs = [f"You do your best work by {STYLE[L['planet']]}, and it tends to develop {WAY[L['house']]}."]
        if L["house"] == 10 or L["planet"] in c["houses"]["10"]["occupants"] or (L["verdict"] == "firm" and d10 >= 1):      # name fields only when more than one factor points the same way
            obs.append(f"Several factors agree on this, so fields worth naming are {WORK_BY_PLANET[L['planet']]}.")
    sun, sat = _k(c, "Sun"), _k(c, "Saturn")
    if sun["verdict"] == "firm" or c["planets"]["Sun"]["house"] == 10 or c["planets"]["Mars"]["house"] == 10:
        obs.append("Taking charge suits you, and others are likely to hand you responsibility." if not minor else "You are comfortable taking the lead in a group, and are often asked to.")
    elif sat["verdict"] == "firm":
        obs.append("You earn trust slowly and keep it. Responsibility is more likely to come through staying power than through pushing forward.")
    elif not minor:
        obs.append("Authority is more likely to come to you through what you know than through seeking it.")
    if not minor and d10 < 0:
        obs.append("The finer chart used for career is more cautious, which points to a slower build.")
    p = ("For now this shows in the subjects and activities you return to without being asked. A choice of career is a long way off, and the chart describes a direction and no more." if minor else
         "Day to day, this can look like being relied on once people have seen how you work." if RANK[L["verdict"]] >= 2 else
         "Day to day, this can look like changing direction once or twice before the right fit appears.")
    return a, obs, p


def _wealth(b, c, minor):
    inc, sav, out = _lord(c, 11), _lord(c, 2), c["planets"][c["houses"]["12"]["lord"]]["house"]
    i, s = RANK[inc["verdict"]], RANK[sav["verdict"]]
    if minor:
        a = ("Money is mostly a matter for adult life. What shows now is your attitude to having, saving and sharing. "
             + ("You are more likely to enjoy spending or giving than saving, so a saving habit learned early will serve you well." if i > s
                else "You are naturally careful with what you have." if s > i else "You are balanced about money, neither careless nor anxious."))
        return a, [], "In everyday terms, pocket money and small goals are the place to practise."
    if i > s:
        a = "Earning comes more easily to you than keeping. Income is the stronger side of your finances, and holding on to it is the part that needs a plan."
    elif s > i:
        a = "You are better at keeping money than at bringing it in quickly. What you have tends to be looked after, and growth in income is the slower side."
    else:
        a = _pick(inc["verdict"], "Earning and saving are both well supported, which is a sound basis for financial stability.", "Earning and saving run at an even, unremarkable level, so results follow habits closely.",
                  "Both earning and saving have real potential that takes time to show.", "Money matters ask for discipline on both sides, earning and saving.")
    obs = [f"Income tends to reach you {WAY[inc['house']]}.", f"Money tends to go out on {SPEND.get(out, R.HOUSE_PLAIN[out])}, so that is the place to watch."]
    p = "In practice a simple rule, such as setting an amount aside before spending, suits this pattern better than relying on windfalls." if s <= i else "In practice you are likely to feel secure with a reserve in place, and to take fewer financial risks than those around you."
    return a, obs, p


def _marriage(b, c, minor):
    from .consult import PARTNER_BY_PLANET, SIGN_TRAITS
    L, h7 = _lord(c, 7), c["houses"]["7"]
    if minor:
        a = ("Partnership is a long term theme for you, well in the future. What the chart shows now is how you treat loyalty and commitment in general. "
             + _pick(L["verdict"], "You take your word seriously, and friends learn they can count on you.", "You are even handed in close ties and seldom dramatic.",
                     "You are loyal, though you may take time to trust.", "Trust comes slowly to you, and that is worth respecting and not rushing."))
        return a, [], "There is nothing to do about this now."
    a = _pick(L["verdict"], "Partnership is a steadying part of your life. A bond, once made, tends to last.", "Partnership runs on an even footing for you, without built in drama.",
              "You are capable of deep commitment, though the relationship may take time to settle or ask for adjustment.", "Partnership asks for patience from you, and tends to reward a late or carefully considered choice.")
    nav = c["planets"][L["planet"]]["navamsa_dignity"]["strength"]
    obs = []
    if h7["occupants"] and (nav >= 1 or L["verdict"] == "firm"):          # a partner is described only when the house, its occupant and the marriage chart agree
        obs.append(f"The chart gives a fairly clear picture of a partner, someone {SIGN_TRAITS[h7['sign']]}. There is also the picture of {PARTNER_BY_PLANET[h7['occupants'][0]]}.")
    else:
        obs.append(f"You are likely to be drawn to someone {SIGN_TRAITS[h7['sign']]}. The chart does not give enough agreeing evidence to say more about a partner than that.")
    if nav >= 1:
        obs.append("The deeper chart read for marriage supports this, which points to a bond that improves with time.")
    elif nav < 0:
        obs.append("The deeper chart read for marriage asks for more patience than the surface suggests.")
    p = f"In everyday terms, a partnership works best for you when it is approached by {STYLE[L['planet']]}."
    return a, obs, p


def _love(b, c, minor):
    L, ven = _lord(c, 5), _k(c, "Venus")
    if minor:
        a = ("At your age this is about friendship and how you attach to people. "
             + _pick(ven["verdict"], "You make friends easily and are generous with affection.", "You are a steady friend, and show it more in what you do than in what you say.",
                     "You feel friendships deeply but may not show it, and can put a friend's wishes ahead of your own.", "You may be slow to open up, and a few close friends suit you better than a crowd."))
        return a, ["You tend to make your closest friends through shared goals, teams and groups." if L["house"] == 11 else f"You tend to make your closest friends {WAY[L['house']]}."], "In everyday terms, being understood matters more to you than being popular." if ven["verdict"] in ("qualified", "weak") else "In everyday terms, people tend to feel at ease around you."
    a = _pick(ven["verdict"], "You express affection easily and tend to attract it in return.", "Affection is steady in your life, shown more in actions than in display.",
              "You feel deeply but may not show it readily, or may put another person's wishes ahead of your own.", "Romance may ask for patience, and closeness tends to grow slowly.")
    obs = [f"Closeness tends to enter your life {WAY[L['house']]}."]
    if RANK[_lord(c, 7)["verdict"]] - RANK[L["verdict"]] >= 2:
        obs.append("Commitment looks stronger than courtship in your chart, so a relationship may improve once it is settled.")
    elif RANK[L["verdict"]] - RANK[_lord(c, 7)["verdict"]] >= 2:
        obs.append("Courtship looks easier than commitment in your chart, so the step from one to the other deserves care.")
    p = "In everyday terms, you are likely to value being understood over being impressed." if ven["verdict"] in ("qualified", "weak") else "In everyday terms, warmth comes naturally to you, and people tend to feel at ease in your company."
    return a, obs, p


def _children(b, c, minor):
    L, jup = _lord(c, 5), _k(c, "Jupiter")
    if minor:
        return ("This is a theme for much later in life. For now the same part of your chart describes creativity and play.", [f"Your creative side shows most {WAY[L['house']]}."],
                "In everyday terms this is about what you make, invent and enjoy for its own sake.")
    a = _pick(jup["verdict"], "Guiding and raising the young is a well supported part of your chart.", "Matters of children are on an even footing in your chart.",
              "The bond with children is real, though it may come with added responsibility or a wait.", "This is an area where patience is asked for, and where care counts for more than plans.")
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
    a = _pick(jup["verdict"], "Faith, philosophy or a sense of purpose comes naturally to you, and you lean on it when life is hard.",
              "You think about meaning quietly and seldom talk about it. Your beliefs are your own business and you let others keep theirs.",
              "Your sense of meaning is likely to deepen as you get older, often after a period of questioning what you were taught.",
              "Ready made beliefs may not satisfy you. What you hold, you will have tested for yourself.")
    obs = [KETU_IN[ketu]]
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
    ctx = {"career": "In school and activities", "love": "With friends"}.get(key, CONTEXT[key]) if minor else CONTEXT[key]
    if minor:
        noun = {"career": "your studies and interests", "love": "friendship"}.get(key, noun)
    grown = not (minor and key in EARLY)                      # lines written about adult work, money and romance are not used for a young person
    strengths, challenges, asset, task = [], [], None, None
    lead = syn["lords"][0]
    if lead["verdict"] == "firm":
        if grown:
            strengths.append(SOLID[key])
        asset = "reliability"
    for k in syn["karakas"]:
        if k["verdict"] == "firm" and len(strengths) < 2:
            strengths.append(f"You bring {NATURAL[k['planet']]} to this part of life.")
            asset = asset or NATURAL[k["planet"]]
    for s in syn["influence_for"][:1]:                       # the single most important outside support, said in terms of this area
        p = _planet_of(s)
        if p:
            strengths.append(f"{ctx}, {GIVES[p]}.")
            asset = asset or NATURAL[p]
    for rid in syn["yogas_for"][:1]:
        strengths.append(f"A recognised combination for {themes.get(rid, 'support')} adds to this area. It is described in the Yogas section, as {yoga_names.get(rid, 'a yoga')}.")
    if lead["verdict"] == "weak":
        if grown:
            challenges.append(HARD[key])
        task = "patience, because results come slowly"
    elif lead["verdict"] == "qualified":
        if grown:
            challenges.append(SLOW[key])
        task = "staying with it until the results show"
    for s in syn["influence_against"][:1]:
        p = _planet_of(s)
        if p:
            challenges.append(f"{ctx}, {ASKS[p]}.")
            task = task or TASK[p]
    if minor and key in LATER | {"wealth"}:
        strengths, challenges = [], []                       # nothing is claimed about adult matters for a young person
    strengths, challenges = list(dict.fromkeys(strengths))[:3], list(dict.fromkeys(challenges))[:3]

    timing, live = [], None
    if minor and key in LATER:
        timing.append("This belongs to later life, so no timing is given at this stage.")
    else:
        from .consult import AREAS, current_influence
        own = AREAS[key]["houses"][0]                        # a later period counts when its planet governs or sits in the area's own house
        primary = {c["houses"][str(own)]["lord"]} | set(c["houses"][str(own)]["occupants"])
        inf = current_influence(bundle, key, now)
        live = inf if inf["level"] != "none" else None
        if inf["level"] == "prominent":
            timing.append("This area is prominent in your life now. " + inf["why"])
        elif inf["level"] == "some":
            timing.append("Your current period has some influence here, though this is not its main theme. " + inf["why"])
        else:
            timing.append("Your current period does not especially emphasize this area.")
        nxt = next((u for u in upcoming(bundle["dasha"], now, 8.0) if not u["is_current"] and u["antardasha"] in primary), None)
        if nxt:
            timing.append(f"It comes {'forward again' if live else 'into focus'} from {_date(nxt['start'])} to {_date(nxt['end'])}, in the {nxt['antardasha']} sub period of your {nxt['mahadasha']} chapter.")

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
    if minor and key in LATER | {"wealth"}:
        timing = [] if key == "wealth" else timing
    from .consult import current_influence as _ci
    inf_now = _ci(bundle, key, now)
    return {"assessment": assessment, "now": inf_now, "primary_now": inf_now["level"] == "prominent", "interpretation": [assessment] + observations, "strengths": strengths, "challenges": challenges, "everyday": [practical],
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
    minor = age < 18
    CH = CHAPTER_YOUNG if minor else CHAPTER
    major = [f"Until {_date(md['end'])}, the broad chapter of your life is about {CH[km['house']]}.",
             _pick(km["verdict"], "It is a chapter that tends to reward what you put into it.", "It is a steady chapter, more about building than about sudden change.",
                   "It gives results, though they tend to come with conditions or after a wait.", "It asks for patience, and is better used for groundwork than for forcing outcomes."),
             f"At {int(age)}, it falls in {STAGE_WORDS[stage(age)]}."]
    if ad["lord"] == md["lord"]:
        sub = [f"Until {_date(ad['end'])} you are in the opening stretch of this chapter, when its themes are at their plainest."]
        combo = ["The opening stretch sets the tone for the years that follow, so habits formed now tend to last."]
    else:
        sub = [f"Within it, until {_date(ad['end'])}, the nearer emphasis is on {CH[ka['house']]}.", ADVICE[ad["lord"]]]
        d = (ka["house"] - km["house"]) % 12 + 1
        combo = ["These two emphases do not sit easily together, so this stretch can feel like effort in two directions at once. Choosing one priority helps." if d in (6, 8, 12)
                 else "The two emphases support each other, so effort in one tends to help the other." if d in (1, 4, 5, 7, 9, 10)
                 else "The two emphases run side by side without much friction."]
    live = [e["name"] for e in yogas["established"] if md["lord"] in e["planets"] or ad["lord"] in e["planets"]]
    if live:
        combo.append(f"This period also brings forward {synthesis._join(live)}, {'a combination' if len(live) == 1 else 'combinations'} described in the Yogas section.")
    focus = [a["label"] for a in sorted(areas.values(), key=lambda a: -a["now"]["score"]) if a["primary_now"] and not (minor and a["key"] in LATER | EARLY)][:3]
    attention = ([f"The {'part' if len(focus) == 1 else 'parts'} of life most directly in play now {'is' if len(focus) == 1 else 'are'} {synthesis._join(focus)}. Other areas are touched only lightly."] if focus else []) + [ADVICE[md["lord"]] if ad["lord"] == md["lord"] else
                 _pick(ka["verdict"], "The nearer influence is well placed in your chart, so this is a good stretch to act on plans.", "The nearer influence is in ordinary condition, so expect steady and unremarkable progress.",
                       "The nearer influence works with some conditions attached, so allow extra time for results.", "The nearer influence is under strain in your chart, so keep plans modest and look after the basics.")]
    ahead = []
    nxt = next((u for u in upcoming(bundle["dasha"], now, 25.0) if not u["is_current"]), None)
    if nxt:
        ahead.append(f"From {_date(nxt['start'])}, the nearer emphasis moves to {CH[c['planets'][nxt['antardasha']]['house']]}.")
    mds = bundle["dasha"]["mahadashas"]
    i = next((n for n, m in enumerate(mds) if m["lord"] == md["lord"] and m["start"] == md["start"]), None)
    after = mds[i + 1] if i is not None and i + 1 < len(mds) else None
    if after:
        then = CHAPTER if age + (datetime.fromisoformat(after["start"]) - now).days / 365.25 >= 18 else CHAPTER_YOUNG
        ahead.append(f"The next major chapter begins on {_date(after['start'])} and turns to {then[c['planets'][after['lord']]['house']]}.")
    cur = mds[i] if i is not None else None
    timeline = {"start": md["start"], "end": md["end"], "lord": md["lord"], "now": now.isoformat(), "next": after["lord"] if after else None,
                "parts": [{"lord": a["lord"], "start": a["start"], "end": a["end"], "current": a["lord"] == ad["lord"] and a["start"] == ad["start"]} for a in (cur or {}).get("antardashas", [])]}
    summary = [f"You are in a chapter of life centred on {CH[km['house']].split(', ')[0]}, which runs until {_date(md['end'])}."
               + ("" if ad["lord"] == md["lord"] else f" For now, until {_date(ad['end'])}, the accent within it falls on {CH[ka['house']].split(', ')[0]}."),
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
    found = patterns(c)
    nature += [x["text"] for x in found[:3]]
    if len(found) < 2:
        extra = _pick(ll["verdict"], "What you start, you can usually carry through.", "", "A recurring pattern in your life is ability that takes time to be recognised.",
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
        distinct = [f"The most distinctive feature of your chart is a combination called {e['name']}.", e["in_life"][0], e["in_life"][1] if len(e["in_life"]) > 1 else ""]
        distinct = [d for d in distinct if d]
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
    return {"title": "Understanding your horoscope", "sections": sections, "patterns": found, "points": [p for s in sections for p in s["points"]],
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
