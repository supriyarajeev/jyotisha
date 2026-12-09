"""Deterministic Rashi, Nakshatra and Pada tests. Acceptance target is 100 percent."""
from fractions import Fraction

import pytest

from jyotisha.zodiac import (NAKSHATRA_SPAN, NAKSHATRAS, PADA_SPAN, RASHIS, nakshatra_of,
                             rashi_of, whole_sign_house)

EPS = Fraction(1, 10**12)   # far below one micro arcsecond

VIMSHOTTARI_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]


def test_table_sizes_and_lord_cycle():
    assert len(RASHIS) == 12 and len(NAKSHATRAS) == 27
    for i, (_, lord) in enumerate(NAKSHATRAS):
        assert lord == VIMSHOTTARI_ORDER[i % 9]
    assert NAKSHATRAS[0][0] == "Ashwini" and NAKSHATRAS[26][0] == "Revati"
    assert NAKSHATRA_SPAN * 27 == 360 and PADA_SPAN * 108 == 360


@pytest.mark.parametrize("k", range(27))
def test_every_nakshatra_start_boundary(k):
    start = k * NAKSHATRA_SPAN
    at = nakshatra_of(start)
    assert (at.index, at.pada) == (k, 1)
    assert at.arc_in_nakshatra == 0.0
    after = nakshatra_of(start + EPS)
    assert (after.index, after.pada) == (k, 1)
    before = nakshatra_of(start - EPS)
    assert (before.index, before.pada) == ((k - 1) % 27, 4)


@pytest.mark.parametrize("p", range(108))
def test_every_pada_boundary(p):
    start = p * PADA_SPAN
    k, pada = divmod(p, 4)
    assert (nakshatra_of(start).index, nakshatra_of(start).pada) == (k, pada + 1)
    assert (nakshatra_of(start + EPS).index, nakshatra_of(start + EPS).pada) == (k, pada + 1)
    prev_k, prev_pada = divmod((p - 1) % 108, 4)
    b = nakshatra_of(start - EPS)
    assert (b.index, b.pada) == (prev_k, prev_pada + 1)


@pytest.mark.parametrize("p", range(108))
def test_pada_middle_and_arcs(p):
    mid = p * PADA_SPAN + PADA_SPAN / 2
    n = nakshatra_of(mid)
    k, pada = divmod(p, 4)
    assert (n.index, n.pada) == (k, pada + 1)
    assert n.arc_in_nakshatra + n.arc_remaining == pytest.approx(float(NAKSHATRA_SPAN), abs=1e-12)
    assert n.degrees_to_next_pada == pytest.approx(float(PADA_SPAN) / 2, abs=1e-12)
    assert 0 < n.fraction_remaining < 1


@pytest.mark.parametrize("s", range(12))
def test_every_rashi_boundary(s):
    start = Fraction(30 * s)
    assert rashi_of(start).index == s
    assert rashi_of(start + EPS).index == s
    assert rashi_of(start - EPS).index == (s - 1) % 12


def test_each_rashi_holds_exactly_nine_padas():
    # 108 padas map onto 12 signs, 9 each. This is the Navamsa structure.
    counts = [0] * 12
    for p in range(108):
        counts[rashi_of(p * PADA_SPAN + PADA_SPAN / 2).index] += 1
    assert counts == [9] * 12


def test_full_circle_sweep_is_monotonic_and_gapless():
    # Every arcminute of the zodiac. Indices never decrease and never skip.
    last_n, last_p, last_r = 0, 1, 0
    for minute in range(360 * 60):
        lon = Fraction(minute, 60)
        n, r = nakshatra_of(lon), rashi_of(lon)
        step = (n.index * 4 + n.pada) - (last_n * 4 + last_p)
        assert step in (0, 1)
        assert r.index - last_r in (0, 1)
        last_n, last_p, last_r = n.index, n.pada, r.index
    assert (last_n, last_p, last_r) == (26, 4, 11)


def test_wraparound_and_negative_input():
    assert nakshatra_of(360).index == 0
    assert nakshatra_of(-EPS).index == 26
    assert rashi_of(725.5).index == 0
    assert rashi_of(359.999999999).name == "Meena"


def test_float_input_is_not_rounded_before_classification():
    # The float just below 13 deg 20 min must stay in Ashwini, the exact boundary is Bharani.
    import math
    boundary = float(NAKSHATRA_SPAN)
    below = math.nextafter(40.0, 0.0) / 3.0
    assert Fraction(below) < NAKSHATRA_SPAN
    assert nakshatra_of(below).index == 0
    assert nakshatra_of(Fraction(40, 3)).index == 1
    # A float is classified by its exact binary value, on whichever side of the boundary it lies.
    assert nakshatra_of(boundary).index == (1 if Fraction(boundary) >= NAKSHATRA_SPAN else 0)


def test_whole_sign_house_numbers():
    assert whole_sign_house(0, 0) == 1
    assert whole_sign_house(11, 0) == 12
    assert whole_sign_house(0, 11) == 2
    assert sorted(whole_sign_house(i, 5) for i in range(12)) == list(range(1, 13))
