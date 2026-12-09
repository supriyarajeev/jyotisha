"""Learn Jyotisha. Each lesson states a principle, shows it in the user's own chart, and gives the exception.

The "in your chart" lines are generated from calculated facts only.
"""
from __future__ import annotations

from .analysis import ASPECTS, COMBUSTION_ORB, EXALTATION, PLANETS
from .consult import HOUSE_MEANS, SIGNIFIES, _ordinal, _planet_line
from .dasha import ORDER
from .zodiac import RASHIS


def lessons(bundle: dict) -> list[dict]:
    c, rec = bundle["analysis"], bundle["record"]
    p, h = c["planets"], c["houses"]
    lagna = c["lagna"]
    strongest = max(PLANETS, key=lambda n: p[n]["dignity"]["strength"])
    weakest = min(PLANETS, key=lambda n: p[n]["dignity"]["strength"])
    combust = [n for n in COMBUSTION_ORB if p[n]["combust"]["is_combust"]]
    retro = [n for n in PLANETS if p[n].get("retrograde")]
    joined = [(n, p[n]["conjunct"]) for n in PLANETS if p[n]["conjunct"]]
    run = bundle["running"]
    out = [
        {"id": "signs", "title": "Rashis and sign lords",
         "principle": "The zodiac is divided into 12 Rashis of 30 degrees. Each is ruled by a planet. Sun rules Simha, Moon rules Karka, and the other five planets rule two signs each.",
         "in_your_chart": [f"Your Lagna is {lagna['sign']}, ruled by {lagna['lord']}. That makes {lagna['lord']} your Lagna lord.",
                           f"Your Moon is in {p['Moon']['sign']}, ruled by {p['Moon']['dispositor']}."],
         "exception": "Rahu and Ketu rule no sign in the scheme used here. Some schools assign them co-rulership, which this application does not apply.",
         "contrast": "The same planet behaves differently by sign. Mars in Makara is exalted, while Mars in Karka is debilitated."},
        {"id": "houses", "title": "Houses and what they govern",
         "principle": "The sign rising at birth is the 1st house. The next sign is the 2nd, and so on. Each house governs an area of life.",
         "in_your_chart": [f"The {_ordinal(n)} house is {h[str(n)]['sign']} ({HOUSE_MEANS[n]})." for n in (1, 4, 7, 10)],
         "exception": "This is the whole sign method. A separate Bhava chart with unequal houses exists in the tradition and can move a planet near a sign edge into the neighbouring house.",
         "contrast": "Change the birth time by two hours and the Lagna usually moves one sign, shifting every planet to a different house while the signs stay the same."},
        {"id": "lordship", "title": "House lordship",
         "principle": "A planet carries the affairs of the houses it rules to the house where it sits. Lords of the 1st, 5th and 9th are considered helpful, and lords of the 6th, 8th and 12th bring strain.",
         "in_your_chart": [f"{n} rules the {' and '.join(_ordinal(x) for x in p[n]['owns_houses'])} and sits in the {_ordinal(p[n]['house'])}." for n in PLANETS],
         "exception": "A planet ruling both a kendra (4th, 7th, 10th) and a trikona (5th, 9th) becomes a yogakaraka and is read as especially helpful, even if it is a natural malefic."
                      + (f" In your chart that is {', '.join(n for n in PLANETS if 'yogakaraka' in p[n]['roles'])}." if any('yogakaraka' in p[n]['roles'] for n in PLANETS) else " No planet has that role for your Lagna."),
         "contrast": "Saturn is a yogakaraka for Vrishabha and Tula Lagnas, but rules the 6th and 7th for Simha Lagna."},
        {"id": "dignity", "title": "Exaltation, debilitation and own sign",
         "principle": "Each planet has a sign of exaltation, the opposite sign of debilitation, and its own signs. " + " ".join(f"{n} is exalted in {RASHIS[s][0]}." for n, (s, _) in EXALTATION.items()),
         "in_your_chart": [f"{_planet_line(c, n)}." for n in PLANETS],
         "exception": f"Dignity is only one factor. In your chart the planet with the best dignity is {strongest} ({p[strongest]['dignity']['status']}) and the weakest by dignity is {weakest} ({p[weakest]['dignity']['status']}), but house placement, aspects and the Navamsa also count.",
         "contrast": "A debilitated planet in a kendra with a strong dispositor is read very differently from a debilitated planet in the 8th house."},
        {"id": "aspects", "title": "Planetary aspects",
         "principle": "Every planet aspects the 7th house from itself. " + " ".join(f"{n} also aspects the {' and '.join(_ordinal(k) for k in ks if k != 7)}." for n, ks in ASPECTS.items() if len(ks) > 1),
         "in_your_chart": [f"{n} in the {_ordinal(p[n]['house'])} aspects the {', '.join(_ordinal(x) for x in p[n]['aspects_houses'])}." for n in ("Mars", "Jupiter", "Saturn")],
         "exception": "Aspects here are counted sign to sign. Degree based orbs, used in Western astrology, are not part of this method.",
         "contrast": "Jupiter's aspect on a house is read as protective. Saturn's aspect on the same house is read as delay or discipline."},
        {"id": "conjunction", "title": "Conjunctions and dispositors",
         "principle": "Planets in the same sign are conjunct and blend their significations. The lord of the sign a planet occupies is its dispositor, and its condition colours the planet's results.",
         "in_your_chart": ([f"{n} is joined by {', '.join(js)} in {p[n]['sign']}." for n, js in joined] or ["No two of the seven planets share a sign in your chart."])
                          + [f"{n} is disposited by {p[n]['dispositor']}." for n in ("Sun", "Moon")],
         "exception": "Two planets each sitting in the other's sign form an exchange (Parivartana), which links their houses strongly."
                      + (f" Your chart has one between {' and '.join(c['exchanges'][0]['planets'])}." if c["exchanges"] else " Your chart has no exchange."),
         "contrast": "Moon with Jupiter forms a well regarded combination. Moon with Saturn is read as a more serious, restrained mind."},
        {"id": "combustion", "title": "Combustion and retrogression",
         "principle": "A planet very close to the Sun is combust and is read as weakened. A planet that appears to move backward is retrograde and is read as acting in an unusual or internalised way.",
         "in_your_chart": [("Combust in your chart. " + ", ".join(combust) + ".") if combust else "No planet is combust in your chart.",
                           ("Retrograde in your chart. " + ", ".join(retro) + ".") if retro else "No planet is retrograde in your chart."],
         "exception": "The Sun and Moon are never retrograde. Rahu and Ketu always move backward and are not called retrograde. Combustion orbs differ by planet and by school.",
         "contrast": "Mercury is combust often because it never strays far from the Sun, so tradition treats its combustion as milder."},
        {"id": "nakshatra", "title": "Nakshatras and their lords",
         "principle": "The zodiac is also divided into 27 Nakshatras of 13 degrees 20 minutes, each with 4 Padas. Each Nakshatra has a ruling planet in the fixed order Ketu, Venus, Sun, Moon, Mars, Rahu, Jupiter, Saturn, Mercury.",
         "in_your_chart": [f"Your Moon is in {p['Moon']['nakshatra']}, Pada {p['Moon']['pada']}, ruled by {p['Moon']['nakshatra_lord']}.",
                           f"Your Lagna degree falls in {rec['lagna']['nakshatra']}, Pada {rec['lagna']['pada']}."],
         "exception": "The 108 Padas map one to one onto the Navamsa signs, which is why Nakshatra Pada and Navamsa are two views of the same division.",
         "contrast": "Two people with the Moon in the same sign can have different birth stars, and so different Dasha sequences."},
        {"id": "varga", "title": "Divisional charts",
         "principle": "Each sign is subdivided to form finer charts for specific matters. The Navamsa (D9) is the most used, for marriage and for confirming a planet's strength.",
         "in_your_chart": [f"{n} is in {p[n]['sign']} in the Rashi chart and {p[n]['navamsa_sign']} in the Navamsa{' (Vargottama)' if p[n]['vargottama'] else ''}." for n in ("Sun", "Moon", "Jupiter", "Venus")],
         "exception": "Fine divisions such as D60 change within a couple of minutes of birth time. They should only be read when the birth time is reliable.",
         "contrast": "A planet exalted in the Rashi chart but debilitated in the Navamsa is read as promising more than it delivers."},
        {"id": "dasha", "title": "Vimshottari Dasha",
         "principle": "Life is divided into planetary periods totalling 120 years. " + ", ".join(f"{n} {y}" for n, y in ORDER) + " years. The lord of the Moon's Nakshatra at birth sets the starting period.",
         "in_your_chart": [f"Your birth star {bundle['dasha']['birth_nakshatra']} is ruled by {bundle['dasha']['starting_lord']}, so life began in {bundle['dasha']['starting_lord']} Mahadasha.",
                           (f"You are now in {run['mahadasha']['lord']} Mahadasha and {run['antardasha']['lord']} Antardasha." if run else "The current date is outside the calculated cycle.")],
         "exception": "Schools differ on the length of the Dasha year. This application uses 365.25 days. A 360 day year shifts later periods by months.",
         "contrast": "Two charts with the same yoga can see it show at very different ages, because the Dasha of the planets involved arrives at different times."},
        {"id": "karakas", "title": "Natural significators",
         "principle": "Each planet naturally signifies certain matters in every chart. " + " ".join(f"{n} signifies {s}." for n, s in SIGNIFIES.items()),
         "in_your_chart": [f"For marriage, tradition looks at the 7th house, its lord {h['7']['lord']} and the significator Venus. {_planet_line(c, 'Venus')}.",
                           f"For career, it looks at the 10th house, its lord {h['10']['lord']} and the significators Sun and Saturn."],
         "exception": "The significator and the house lord can disagree. An astrologer weighs both and does not let one factor decide.",
         "contrast": "A strong 7th lord with a weak Venus is read differently from a weak 7th lord with a strong Venus."},
    ]
    return out
