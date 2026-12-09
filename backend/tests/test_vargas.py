"""Divisional charts. Hand worked cases for every rule plus structural checks."""
from fractions import Fraction

import pytest

from jyotisha.vargas import TIME_SENSITIVE, VARGAS, all_vargas, varga_sign
from jyotisha.zodiac import PADA_SPAN, RASHIS

S = {r[1]: i for i, r in enumerate(RASHIS)}       # English sign name to index


def at(sign, deg):
    return S[sign] * 30 + Fraction(deg)


CASES = [
    # varga, sign, degree, expected sign
    (2, "Aries", 10, "Leo"), (2, "Aries", 20, "Cancer"), (2, "Taurus", 10, "Cancer"), (2, "Taurus", 20, "Leo"),
    (3, "Aries", 5, "Aries"), (3, "Aries", 15, "Leo"), (3, "Aries", 25, "Sagittarius"), (3, "Pisces", 25, "Scorpio"),
    (4, "Aries", 1, "Aries"), (4, "Aries", 8, "Cancer"), (4, "Aries", 16, "Libra"), (4, "Aries", 23, "Capricorn"),
    (7, "Aries", 0, "Aries"), (7, "Aries", 29, "Libra"), (7, "Taurus", 0, "Scorpio"), (7, "Taurus", 29, "Taurus"),
    (9, "Aries", 0, "Aries"), (9, "Aries", "10/3", "Taurus"), (9, "Taurus", 0, "Capricorn"), (9, "Gemini", 0, "Libra"),
    (9, "Cancer", 0, "Cancer"), (9, "Pisces", 29, "Pisces"),
    (10, "Aries", 0, "Aries"), (10, "Aries", 3, "Taurus"), (10, "Taurus", 0, "Capricorn"), (10, "Taurus", 29, "Libra"),
    (12, "Aries", 0, "Aries"), (12, "Aries", "5/2", "Taurus"), (12, "Leo", 29, "Cancer"),
    (16, "Aries", 0, "Aries"), (16, "Taurus", 0, "Leo"), (16, "Gemini", 0, "Sagittarius"), (16, "Cancer", 2, "Taurus"),
    (20, "Aries", 0, "Aries"), (20, "Taurus", 0, "Sagittarius"), (20, "Gemini", 0, "Leo"), (20, "Aries", "3/2", "Taurus"),
    (24, "Aries", 0, "Leo"), (24, "Taurus", 0, "Cancer"), (24, "Aries", "5/4", "Virgo"),
    (30, "Aries", 3, "Aries"), (30, "Aries", 7, "Aquarius"), (30, "Aries", 12, "Sagittarius"), (30, "Aries", 20, "Gemini"), (30, "Aries", 27, "Libra"),
    (30, "Taurus", 3, "Taurus"), (30, "Taurus", 8, "Virgo"), (30, "Taurus", 15, "Pisces"), (30, "Taurus", 22, "Capricorn"), (30, "Taurus", 27, "Scorpio"),
    (60, "Aries", "1/4", "Aries"), (60, "Aries", "3/4", "Taurus"), (60, "Aries", "25/4", "Aries"), (60, "Pisces", "59/2", "Aquarius"),
]


@pytest.mark.parametrize("varga,sign,deg,expected", CASES)
def test_hand_worked_cases(varga, sign, deg, expected):
    assert RASHIS[varga_sign(at(sign, deg), varga)][1] == expected


def test_thirteen_vargas_supported_with_documented_methods():
    assert sorted(VARGAS) == [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 30, 60]
    for name, area, method in VARGAS.values():
        assert name and area and len(method) > 20
    assert set(TIME_SENSITIVE) == {16, 20, 24, 30, 60}
    with pytest.raises(ValueError):
        varga_sign(10, 5)


def test_navamsa_equals_the_nakshatra_pada_sequence():
    for p in range(108):
        assert varga_sign(p * PADA_SPAN + PADA_SPAN / 2, 9) == p % 12
        assert varga_sign(p * PADA_SPAN, 9) == p % 12


@pytest.mark.parametrize("n", [3, 4, 7, 9, 10, 12, 16, 20, 24, 60])
def test_equal_part_vargas_change_exactly_at_part_boundaries(n):
    part = Fraction(30, n)
    eps = Fraction(1, 10**9)
    for sign in range(12):
        seen = []
        for k in range(n):
            start = sign * 30 + k * part
            a, b = varga_sign(start, n), varga_sign(start + part - eps, n)
            assert a == b                      # constant inside a part
            seen.append(a)
        for x, y in zip(seen, seen[1:]):
            assert x != y                      # changes at every boundary
        assert all(0 <= x < 12 for x in seen)


def test_hora_uses_only_the_sun_and_moon_signs():
    for minute in range(0, 360 * 60, 7):
        assert varga_sign(Fraction(minute, 60), 2) in (S["Leo"], S["Cancer"])


def test_trimsamsa_never_lands_in_leo_or_cancer():
    seen = {varga_sign(Fraction(m, 60), 30) for m in range(0, 360 * 60, 5)}
    assert seen == set(range(12)) - {S["Leo"], S["Cancer"]}


def test_all_vargas_structure_and_warnings():
    out = all_vargas({"Lagna": 64.1477, "Sun": 199.1164, "Moon": 277.859})
    assert set(out) == {str(n) for n in VARGAS}
    assert out["1"]["placements"] == {"Lagna": 3, "Sun": 7, "Moon": 10}
    assert "birth_time_warning" in out["60"] and "birth_time_warning" not in out["9"]
    for v in out.values():
        assert all(1 <= s <= 12 for s in v["placements"].values())


def test_float_and_fraction_inputs_agree_away_from_boundaries():
    for lon in (12.3456, 187.001, 359.4, 45.6789):
        for n in VARGAS:
            assert varga_sign(lon, n) == varga_sign(Fraction(lon), n)
