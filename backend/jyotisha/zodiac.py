"""Rashi, Nakshatra and Pada from an exact sidereal longitude.

All boundary decisions use exact rational arithmetic (fractions.Fraction).
A float longitude is converted to the exact rational it represents, so no
rounding happens before the sign, Nakshatra or Pada is decided.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import floor
from typing import Union

Number = Union[int, float, Fraction]

RASHIS = (
    ("Mesha", "Aries", "Mars"),
    ("Vrishabha", "Taurus", "Venus"),
    ("Mithuna", "Gemini", "Mercury"),
    ("Karka", "Cancer", "Moon"),
    ("Simha", "Leo", "Sun"),
    ("Kanya", "Virgo", "Mercury"),
    ("Tula", "Libra", "Venus"),
    ("Vrishchika", "Scorpio", "Mars"),
    ("Dhanu", "Sagittarius", "Jupiter"),
    ("Makara", "Capricorn", "Saturn"),
    ("Kumbha", "Aquarius", "Saturn"),
    ("Meena", "Pisces", "Jupiter"),
)

# The 27 Nakshatras with their Vimshottari lords, in order from 0 degrees Mesha.
NAKSHATRAS = (
    ("Ashwini", "Ketu"), ("Bharani", "Venus"), ("Krittika", "Sun"),
    ("Rohini", "Moon"), ("Mrigashira", "Mars"), ("Ardra", "Rahu"),
    ("Punarvasu", "Jupiter"), ("Pushya", "Saturn"), ("Ashlesha", "Mercury"),
    ("Magha", "Ketu"), ("Purva Phalguni", "Venus"), ("Uttara Phalguni", "Sun"),
    ("Hasta", "Moon"), ("Chitra", "Mars"), ("Swati", "Rahu"),
    ("Vishakha", "Jupiter"), ("Anuradha", "Saturn"), ("Jyeshtha", "Mercury"),
    ("Mula", "Ketu"), ("Purva Ashadha", "Venus"), ("Uttara Ashadha", "Sun"),
    ("Shravana", "Moon"), ("Dhanishta", "Mars"), ("Shatabhisha", "Rahu"),
    ("Purva Bhadrapada", "Jupiter"), ("Uttara Bhadrapada", "Saturn"), ("Revati", "Mercury"),
)

RASHI_SPAN = Fraction(30)
NAKSHATRA_SPAN = Fraction(40, 3)   # 13 degrees 20 minutes
PADA_SPAN = Fraction(10, 3)        # 3 degrees 20 minutes
FULL_CIRCLE = Fraction(360)


def _exact(longitude: Number) -> Fraction:
    lon = Fraction(longitude)
    if isinstance(longitude, float) and longitude != longitude:  # NaN guard
        raise ValueError("Longitude is NaN")
    return lon % FULL_CIRCLE


@dataclass(frozen=True)
class RashiPosition:
    index: int            # 0 = Mesha
    number: int           # 1 = Mesha
    name: str
    english: str
    lord: str
    degrees_in_rashi: float
    degrees_to_next_rashi: float


@dataclass(frozen=True)
class NakshatraPosition:
    index: int            # 0 = Ashwini
    number: int           # 1 = Ashwini
    name: str
    lord: str
    pada: int             # 1 to 4
    arc_in_nakshatra: float
    arc_remaining: float
    fraction_remaining: float
    degrees_to_next_pada: float
    degrees_to_next_nakshatra: float


def rashi_of(longitude: Number) -> RashiPosition:
    lon = _exact(longitude)
    idx = floor(lon / RASHI_SPAN)
    within = lon - idx * RASHI_SPAN
    name, english, lord = RASHIS[idx]
    return RashiPosition(idx, idx + 1, name, english, lord, float(within), float(RASHI_SPAN - within))


def nakshatra_of(longitude: Number) -> NakshatraPosition:
    lon = _exact(longitude)
    idx = floor(lon / NAKSHATRA_SPAN)
    within = lon - idx * NAKSHATRA_SPAN
    pada_idx = floor(within / PADA_SPAN)
    remaining = NAKSHATRA_SPAN - within
    to_next_pada = (pada_idx + 1) * PADA_SPAN - within
    name, lord = NAKSHATRAS[idx]
    return NakshatraPosition(
        index=idx,
        number=idx + 1,
        name=name,
        lord=lord,
        pada=pada_idx + 1,
        arc_in_nakshatra=float(within),
        arc_remaining=float(remaining),
        fraction_remaining=float(remaining / NAKSHATRA_SPAN),
        degrees_to_next_pada=float(to_next_pada),
        degrees_to_next_nakshatra=float(remaining),
    )


def whole_sign_house(planet_rashi_index: int, lagna_rashi_index: int) -> int:
    """House number 1 to 12 counted from the Lagna sign. Whole sign convention."""
    return (planet_rashi_index - lagna_rashi_index) % 12 + 1


def format_dms(degrees: float) -> str:
    """Degrees, minutes, seconds for display only. Never used for decisions."""
    total_seconds = round(abs(degrees) * 3600 * 100) / 100
    d = int(total_seconds // 3600)
    m = int((total_seconds - d * 3600) // 60)
    s = total_seconds - d * 3600 - m * 60
    return f"{d:02d}°{m:02d}'{s:05.2f}\""
