"""Cross check against PyJHora, an independent Jyotisha library.

PyJHora was written separately and its author verified it against the worked
examples in P. V. R. Narasimha Rao's textbook. It shares the Swiss Ephemeris
with this engine for raw astronomy, so the value of this suite is in the
Jyotisha layer. Ayanamsha handling, the 13 divisional chart rules and the
Vimshottari sequence are all independent implementations.

Known convention differences, documented in CALCULATION_CONVENTIONS.md.
1. PyJHora uses true positions. This engine uses apparent positions. The gap is up to about 40 arcseconds.
2. PyJHora's default Dasha year is the true sidereal solar year, measured by the Sun's return to its birth
   longitude. This engine uses a mean year of fixed length. Under PyJHora's default, dates differ from this
   engine by up to about 5 days. With PyJHora switched to a mean year the two agree exactly, which is what
   the Dasha test below checks.
3. PyJHora's default Hora chart is a different variant. Its method 2 is the Parashara Hora used here.

Skipped when PyJHora is not installed (pip install --no-deps PyJHora).
"""
import random
from datetime import datetime, timedelta, timezone

import pytest

pytest.importorskip("jhora")
from jhora import const, utils  # noqa: E402
from jhora.horoscope.chart import charts  # noqa: E402
from jhora.horoscope.dhasa.graha import vimsottari  # noqa: E402
from jhora.panchanga import drik  # noqa: E402

from jyotisha.config import CalculationConfig  # noqa: E402
from jyotisha.dasha import vimshottari  # noqa: E402
from jyotisha.ephemeris import SwissEphemerisEngine  # noqa: E402
from jyotisha.vargas import VARGAS, varga_sign  # noqa: E402

NAMES = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
ENGINE = SwissEphemerisEngine()
TRUE_NODE = CalculationConfig(node_type="true")


def _cases(n, seed):
    rng = random.Random(seed)
    for _ in range(n):
        y, m, d = rng.randint(1930, 2025), rng.randint(1, 12), rng.randint(1, 28)
        hh, mm = rng.randint(0, 23), rng.randint(0, 59)
        lat, lon = rng.uniform(-45, 60), rng.uniform(-120, 140)
        yield (y, m, d), (hh, mm, 0), lat, lon, float(round(lon / 15))


def _jhora_d1(dob, tob, lat, lon, tz):
    drik.set_ayanamsa_mode("LAHIRI")
    place = drik.Place("x", lat, lon, tz)
    jd = utils.julian_day_number(dob, tob)
    return place, jd, {p: s * 30 + deg for p, (s, deg) in charts.divisional_chart(jd, place, divisional_chart_factor=1)}


def _sep(a, b):
    return abs((a - b + 180) % 360 - 180)


def test_sidereal_longitudes_and_lagna_agree_on_60_random_charts():
    worst = 0.0
    for dob, tob, lat, lon, tz in _cases(60, 101):
        _, _, ref = _jhora_d1(dob, tob, lat, lon, tz)
        utc = datetime(*dob, *tob, tzinfo=timezone.utc) - timedelta(hours=tz)
        jd = ENGINE.julian_day(utc)
        mine = ENGINE.positions(jd.jd_ut, TRUE_NODE)
        asc, _ = ENGINE.ascendant(jd.jd_ut, lat, lon, TRUE_NODE)
        for i, name in enumerate(NAMES):
            worst = max(worst, _sep(mine[name].longitude, ref[i]))
            assert _sep(mine[name].longitude, ref[i]) < 1.5 / 60, (name, dob, tob)      # 1.5 arcminutes
        assert _sep(asc, ref["L"]) < 1.5 / 60, ("Lagna", dob, tob)
    assert worst > 0          # the two engines are not the same code path


def test_all_thirteen_divisional_charts_agree_on_80_random_charts():
    compared = 0
    for dob, tob, lat, lon, tz in _cases(80, 7):
        place, jd, d1 = _jhora_d1(dob, tob, lat, lon, tz)
        for n in VARGAS:
            if n == 1:
                continue
            kwargs = {"chart_method": 2} if n == 2 else {}
            for point, (sign, _) in charts.divisional_chart(jd, place, divisional_chart_factor=n, **kwargs):
                assert varga_sign(d1[point], n) == sign, (f"D{n}", point, d1[point])
                compared += 1
    assert compared == 80 * 12 * 10


@pytest.mark.parametrize("mode,year_days", [("MEAN_TROPICAL_YEAR", const.tropical_year), ("MEAN_SIDEREAL_YEAR", const.sidereal_year)])
def test_vimshottari_sequence_and_dates_agree_under_the_same_year_convention(mode, year_days):
    saved = const.dhasa_year_duration_default
    const.dhasa_year_duration_default = getattr(const.DHASA_YEAR_DURATION, mode)
    try:
        periods = 0
        for dob, tob, lat, lon, tz in _cases(30, 99):
            place, jd, d1 = _jhora_d1(dob, tob, lat, lon, tz)
            _, rows = vimsottari.get_dhasa_antardhasa(dob, tob, place)
            utc = datetime(*dob, *tob, tzinfo=timezone.utc) - timedelta(hours=tz)
            mine = vimshottari(d1[1], utc, year_days)
            flat = [(md["lord"], ad["lord"], ad["start"]) for md in mine["mahadashas"] for ad in md["antardashas"]]
            assert len(rows) >= 81
            for ((a, b), (y, m, d, h), _), (ml, al, start) in zip(rows[:81], flat):
                assert (NAMES[a], NAMES[b]) == (ml, al)
                ref = datetime(y, m, d, tzinfo=timezone.utc) + timedelta(hours=h - tz)
                assert abs((datetime.fromisoformat(start) - ref).total_seconds()) < 120, (dob, ml, al)     # two minutes
                periods += 1
        assert periods == 30 * 81
    finally:
        const.dhasa_year_duration_default = saved
