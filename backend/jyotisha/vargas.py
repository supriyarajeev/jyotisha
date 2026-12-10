"""Divisional charts (Vargas). One explicit rule per chart. No generic formula.

Each rule is the commonly taught Parashari assignment. Sign index 0 is Mesha.
Odd signs are Mesha, Mithuna, Simha and so on (even index). Movable signs have
index 0, 3, 6, 9. Fixed 1, 4, 7, 10. Dual 2, 5, 8, 11.

The methods are cross checked against the independent PyJHora library in
tests/test_reference_pyjhora.py. Verse level source records are still pending,
see ASTROLOGY_RULES.md.
"""
from __future__ import annotations

from fractions import Fraction
from math import floor
from typing import Union

Number = Union[int, float, Fraction]

VARGAS = {
    1: ("Rashi", "Overall life", "The birth chart itself."),
    2: ("Hora", "Wealth and resources",
        "Each sign is halved. In odd signs the first half is the Sun's Hora (Simha) and the second the Moon's (Karka). In even signs the order is reversed."),
    3: ("Drekkana", "Siblings, courage and initiative",
        "Each sign is cut in three parts of 10 degrees. They map to the sign itself, the fifth from it and the ninth from it."),
    4: ("Chaturthamsa", "Property and fortune",
        "Four parts of 7 degrees 30 minutes. They map to the sign itself, then the fourth, seventh and tenth from it."),
    7: ("Saptamsa", "Children",
        "Seven equal parts. Counting starts from the sign itself in odd signs and from the seventh sign in even signs."),
    9: ("Navamsa", "Marriage, dharma and planetary strength",
        "Nine parts of 3 degrees 20 minutes. Counting starts from the sign itself in movable signs, the ninth in fixed signs and the fifth in dual signs."),
    10: ("Dasamsa", "Career and profession",
         "Ten parts of 3 degrees. Counting starts from the sign itself in odd signs and from the ninth sign in even signs."),
    12: ("Dvadasamsa", "Parents and ancestry",
         "Twelve parts of 2 degrees 30 minutes, counted from the sign itself."),
    16: ("Shodasamsa", "Comforts and conveyances",
         "Sixteen equal parts. Counting starts from Mesha in movable signs, Simha in fixed signs and Dhanu in dual signs."),
    20: ("Vimshamsa", "Spirituality",
         "Twenty parts of 1 degree 30 minutes. Counting starts from Mesha in movable signs, Dhanu in fixed signs and Simha in dual signs."),
    24: ("Chaturvimshamsa", "Education and learning",
         "Twenty four parts of 1 degree 15 minutes. Counting starts from Simha in odd signs and Karka in even signs."),
    30: ("Trimsamsa", "Difficulties and misfortunes",
         "Five unequal parts ruled by Mars, Saturn, Jupiter, Mercury and Venus in odd signs (5, 5, 8, 7, 5 degrees) and in the reverse order in even signs. Each part maps to that planet's odd or even sign."),
    60: ("Shashtiamsa", "Advanced karmic interpretation",
         "Sixty parts of 30 minutes of arc, counted from the sign itself."),
}

# What each chart is for and how it is read against the birth chart. Sanskrit name in IAST, English name,
# what it examines, how it relates to D1, and the D1 house whose lord is followed into this chart.
VARGA_GUIDE = {
    1: ("Rāśi", "Birth chart", "The whole life. The body, temperament and all twelve houses.",
        "This is the root chart. Every divisional chart is a finer reading of these same planetary positions.", None),
    2: ("Horā", "Half division", "Wealth, resources and the means of sustenance.",
        "Read with the 2nd house of the birth chart. Each planet falls in the Sun's Hora (Simha) or the Moon's Hora (Karka), so houses are not counted here.", 2),
    3: ("Drekkāṇa", "Third division", "Siblings, courage and personal initiative.",
        "Read with the 3rd house of the birth chart and its lord.", 3),
    4: ("Caturthāṃśa", "Fourth division", "Property, fixed assets and settled fortune.",
        "Read with the 4th house of the birth chart and its lord.", 4),
    7: ("Saptāṃśa", "Seventh division", "Children and what a person brings into being.",
        "Read with the 5th house of the birth chart, its lord and Jupiter.", 5),
    9: ("Navāṃśa", "Ninth division", "Marriage, dharma and the inner strength of every planet.",
        "Read beside the birth chart for every planet. A planet in the same sign in both is Vargottama and is read as steady. For marriage it is read with the 7th house of the birth chart.", 7),
    10: ("Daśāṃśa", "Tenth division", "Career, profession and public standing.",
         "Read with the 10th house of the birth chart and its lord.", 10),
    12: ("Dvādaśāṃśa", "Twelfth division", "Parents and ancestry.",
         "Read with the 4th and 9th houses of the birth chart.", 9),
    16: ("Ṣoḍaśāṃśa", "Sixteenth division", "Comforts, conveyances and contentment.",
         "Read with the 4th house of the birth chart and Venus.", 4),
    20: ("Viṃśāṃśa", "Twentieth division", "Spiritual practice and devotion.",
         "Read with the 5th and 9th houses of the birth chart.", 9),
    24: ("Caturviṃśāṃśa", "Twenty fourth division", "Education, learning and knowledge.",
         "Read with the 4th and 5th houses of the birth chart and Mercury.", 4),
    30: ("Triṃśāṃśa", "Thirtieth division", "Difficulties, misfortune and what tests a person.",
         "Read with the 6th and 8th houses of the birth chart. Five planets rule its parts, so nothing falls in Simha or Karka.", 6),
    60: ("Ṣaṣṭyaṃśa", "Sixtieth division", "A very fine reading, traditionally linked with past karma and used to confirm the other charts.",
         "Read only after the birth chart and the Navamsa, and only when the birth time is known precisely.", 1),
}

# Changes sign every few minutes of birth time or less. Needs a reliable birth time.
TIME_SENSITIVE = {16: 8, 20: 6, 24: 5, 30: 8, 60: 2}   # varga -> approximate minutes of clock time per Lagna part

_TRIMSAMSA_ODD = ((5, 0), (10, 10), (18, 8), (25, 2), (30, 6))     # upper bound in degrees, sign index
_TRIMSAMSA_EVEN = ((5, 1), (12, 5), (20, 11), (25, 9), (30, 7))


def varga_sign(longitude: Number, varga: int) -> int:
    """Sign index 0 to 11 occupied in the given divisional chart."""
    if varga not in VARGAS:
        raise ValueError(f"Unsupported varga D{varga}")
    lon = Fraction(longitude) % 360
    sign = floor(lon / 30)
    deg = lon - sign * 30
    odd = sign % 2 == 0
    quality = sign % 3            # 0 movable, 1 fixed, 2 dual

    if varga == 1:
        return sign
    if varga == 2:
        first_half = deg < 15
        sun_hora = first_half if odd else not first_half
        return 4 if sun_hora else 3
    if varga == 3:
        return (sign + 4 * floor(deg / 10)) % 12
    if varga == 4:
        return (sign + 3 * floor(deg / Fraction(15, 2))) % 12
    if varga == 7:
        part = floor(deg / Fraction(30, 7))
        return ((sign if odd else sign + 6) + part) % 12
    if varga == 9:
        return floor(lon / Fraction(10, 3)) % 12
    if varga == 10:
        part = floor(deg / 3)
        return ((sign if odd else sign + 8) + part) % 12
    if varga == 12:
        return (sign + floor(deg / Fraction(5, 2))) % 12
    if varga == 16:
        return ((0, 4, 8)[quality] + floor(deg / Fraction(30, 16))) % 12
    if varga == 20:
        return ((0, 8, 4)[quality] + floor(deg / Fraction(3, 2))) % 12
    if varga == 24:
        return ((4 if odd else 3) + floor(deg / Fraction(5, 4))) % 12
    if varga == 30:
        for upper, target in (_TRIMSAMSA_ODD if odd else _TRIMSAMSA_EVEN):
            if deg < upper:
                return target
        raise AssertionError("unreachable")
    if varga == 60:
        return (sign + floor(deg * 2)) % 12
    raise AssertionError("unreachable")


def all_vargas(longitudes: dict[str, float]) -> dict:
    """Sign placement of every point in every supported divisional chart."""
    out = {}
    for n, (name, area, method) in VARGAS.items():
        placements = {point: varga_sign(lon, n) + 1 for point, lon in longitudes.items()}
        entry = {"number": n, "name": name, "area": area, "method": method, "placements": placements}
        if n in TIME_SENSITIVE:
            entry["birth_time_warning"] = (
                f"The Lagna changes sign in this chart about every {TIME_SENSITIVE[n]} minutes of clock time. "
                "Use it only when the birth time is reliable to that level."
            )
        out[str(n)] = entry
    return out


def _boundaries(varga: int, odd: bool) -> list:
    """Degrees inside a sign where the divisional sign can change. Zero is the start of the sign."""
    if varga == 30:
        return [Fraction(0)] + [Fraction(u) for u, _ in (_TRIMSAMSA_ODD if odd else _TRIMSAMSA_EVEN)][:-1]
    part = Fraction(30, varga)
    return [part * i for i in range(varga)]


def degrees_to_change(longitude: Number, varga: int) -> tuple:
    """Exact arc to the nearest points behind and ahead where this point's sign in the given divisional chart changes.

    Returned as (degrees behind, degrees ahead). A boundary that does not change the sign is skipped, which happens
    in the Hora at every sign boundary.
    """
    lon = Fraction(longitude) % 360
    here = varga_sign(lon, varga)
    tiny = Fraction(1, 10**9)
    marks = sorted({(s * 30 + b) for s in range(-1, 14) for b in _boundaries(varga, s % 2 == 0)})
    ahead = next(m - lon for m in marks if m > lon and varga_sign(m % 360, varga) != here)
    behind = next(lon - m for m in reversed(marks) if m <= lon and varga_sign((m - tiny) % 360, varga) != here)
    return behind, ahead
