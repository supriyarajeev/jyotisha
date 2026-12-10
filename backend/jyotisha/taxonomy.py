"""The sixteen life areas. This is the one place they are defined.

Every screen, API response, question router and PDF reads the label, the definition and the order from here.
`key` is the short name the rule engine has always used. `id` is the stable public identifier. Either is accepted
on input, along with the legacy names in ALIASES, so saved links and older API callers keep working.

The first fifteen areas are read by the rule engine from houses, lords and significators. The sixteenth is
integrative. It is assembled from the Dasha periods and the other fifteen, and has no houses of its own.
"""
from __future__ import annotations

TAXONOMY_VERSION = "2"          # 1 was the original sixteen. 2 is this list
RULES_VERSION = "3"             # interpretation and yoga rule wording and statuses
TEMPLATE_VERSION = "4"          # PDF layouts

# (id, engine key, label, definition, houses, supporting houses, significators, divisional chart)
LIFE_AREAS = (
    ("self_health_vitality", "health", "Self, Health & Vitality", "Physical constitution, wellbeing, temperament and resilience.", (1,), (6, 8), ("Sun", "Moon"), 1),
    ("career_profession_purpose", "career", "Career, Profession & Purpose", "Work, professional growth, recognition, leadership and vocation.", (10,), (6, 2, 11), ("Sun", "Saturn", "Mercury", "Jupiter"), 10),
    ("wealth_income_stability", "wealth", "Wealth, Income & Financial Stability", "Earnings, accumulated wealth, financial growth and resources.", (2, 11), (5, 9), ("Jupiter", "Venus"), 2),
    ("marriage_partnership", "marriage", "Marriage & Partnership", "Marriage, spouse, compatibility themes and committed partnerships.", (7,), (2, 4), ("Venus", "Jupiter"), 9),
    ("love_relationships", "love", "Love & Relationships", "Romance, interpersonal relationships and meaningful connections.", (5,), (7, 11), ("Venus",), 9),
    ("children_progeny", "children", "Children & Progeny", "Children, parenthood and related traditional indications.", (5,), (9,), ("Jupiter",), 7),
    ("education_knowledge", "education", "Education, Knowledge & Intelligence", "Schooling, higher education, learning, research and intellectual ability.", (4, 5, 9), (2,), ("Mercury", "Jupiter"), 24),
    ("home_property_assets", "home", "Home, Property & Assets", "Residence, land, property, vehicles and domestic comforts.", (4,), (2, 11), ("Moon", "Mars", "Venus"), 4),
    ("parents_family", "parents", "Parents & Family", "Mother, father, family bonds and parental relationships.", (9, 4), (), ("Sun", "Moon"), 12),
    ("siblings_courage", "courage", "Siblings, Courage & Initiative", "Siblings, confidence, effort, communication and personal enterprise.", (3,), (11,), ("Mars",), 3),
    ("friends_networks_gains", "friends", "Friends, Networks & Social Gains", "Friendships, professional networks, supporters, communities and gains.", (11,), (3,), ("Jupiter",), 1),
    ("fortune_dharma", "fortune", "Fortune, Dharma & Opportunities", "Luck, mentors, values, higher learning and opportunities.", (9,), (5, 11), ("Jupiter",), 9),
    ("challenges_recovery", "obstacles", "Challenges, Obstacles & Recovery", "Debts, disputes, competition, setbacks and resilience.", (6, 8, 12), (), ("Saturn",), 30),
    ("foreign_travel_settlement", "foreign", "Travel, Foreign Connections & Settlement", "Long-distance journeys, overseas opportunities and life abroad.", (12, 9), (7, 4), ("Rahu",), 1),
    ("spirituality_inner_growth", "spirituality", "Spirituality & Inner Growth", "Spiritual practice, devotion, introspection and liberation.", (9, 12), (5,), ("Jupiter", "Ketu"), 20),
    ("life_phases_timing", "timing", "Life Phases, Turning Points & Timing", "Major life periods, transitions and the influence of planetary Dashas.", (), (), (), 1),
)
TIMING_KEY = "timing"
IDS = [a[0] for a in LIFE_AREAS]
KEY_OF = {a[0]: a[1] for a in LIFE_AREAS}
ID_OF = {a[1]: a[0] for a in LIFE_AREAS}
LABEL = {a[1]: a[2] for a in LIFE_AREAS}
DEFINITION = {a[1]: a[3] for a in LIFE_AREAS}
ORDER = [a[1] for a in LIFE_AREAS]
# Names used before taxonomy version 2. Advanced studies was merged into Education, Knowledge & Intelligence.
ALIASES = {"higher_education": "education", "advanced_studies": "education", "life_phases": "timing"}
HOMEPAGE_LINE = ("Health, wealth, career, marriage, education, family, spirituality and more — explored through the houses, planetary lords, "
                 "Yogas, divisional charts and Dasha timing.")
# Assessment labels. They summarise the balance of traditional factors found. They are not probabilities.
ASSESSMENT = {"Strong traditional support": "Strong supporting indications", "Moderate traditional support": "Supporting indications",
              "Mixed traditional factors": "Mixed indications", "Challenging traditional factors": "Notable challenges or qualifications",
              "Insufficient verified evidence": "Insufficient evidence for a firm assessment"}


def resolve(name: str):
    """The engine key for a canonical id, an engine key or a legacy name. None when it is not a life area."""
    if not isinstance(name, str):
        return None
    n = name.strip()
    if n in KEY_OF:
        return KEY_OF[n]
    if n in ID_OF:
        return n
    return ALIASES.get(n)


def versions() -> dict:
    from . import __version__
    return {"engine": __version__, "taxonomy": TAXONOMY_VERSION, "interpretation_rules": RULES_VERSION, "pdf_template": TEMPLATE_VERSION}
