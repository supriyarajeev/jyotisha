"""Astronomical validation against sources that share no code with Swiss Ephemeris.

1. PyMeeus (VSOP87 planetary theory and the Meeus lunar theory). Independent
   implementation, lower precision, so tolerances are set by PyMeeus accuracy.
2. Published instants of equinoxes, solstices, new moons and full moons.
3. An ascendant computed here from first principles (sidereal time and obliquity
   taken from PyMeeus).

Conventions are aligned before comparing. Tropical apparent geocentric
longitudes of date are compared with tropical apparent longitudes of date.
"""
import math
from datetime import datetime, timezone

import pytest
from pymeeus.Coordinates import equatorial2ecliptical, nutation_longitude, true_obliquity
from pymeeus.Epoch import Epoch
from pymeeus.Jupiter import Jupiter
from pymeeus.Mars import Mars
from pymeeus.Mercury import Mercury
from pymeeus.Moon import Moon
from pymeeus.Saturn import Saturn
from pymeeus.Sun import Sun
from pymeeus.Venus import Venus

from jyotisha.config import CalculationConfig
from jyotisha.ephemeris import SwissEphemerisEngine

ENGINE = SwissEphemerisEngine()
CFG = CalculationConfig()

DATES = [
    datetime(1925, 3, 9, 4, 15, tzinfo=timezone.utc),
    datetime(1947, 8, 14, 18, 30, tzinfo=timezone.utc),
    datetime(1969, 7, 20, 20, 17, tzinfo=timezone.utc),
    datetime(1990, 1, 15, 1, 0, tzinfo=timezone.utc),
    datetime(2000, 1, 1, 12, 0, tzinfo=timezone.utc),
    datetime(2012, 2, 29, 6, 10, tzinfo=timezone.utc),
    datetime(2026, 12, 8, 0, 0, tzinfo=timezone.utc),
    datetime(2040, 6, 30, 23, 59, tzinfo=timezone.utc),
]


def diff(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def _planet_longitude(cls, epoch: Epoch) -> float:
    ra, dec, _ = cls.geocentric_position(epoch)
    lon, _ = equatorial2ecliptical(ra, dec, true_obliquity(epoch))
    return float(lon) % 360.0


@pytest.mark.parametrize("utc", DATES)
def test_sun_and_moon_match_independent_theory(utc):
    jd = ENGINE.julian_day(utc)
    pos = ENGINE.positions(jd.jd_ut, CFG)
    epoch = Epoch(jd.jd_tt)
    sun = float(Sun.apparent_geocentric_position(epoch)[0]) % 360.0
    moon = float(Moon.apparent_ecliptical_pos(epoch)[0]) % 360.0
    assert diff(pos["Sun"].tropical_longitude, sun) < 0.001      # 3.6 arcseconds
    assert diff(pos["Moon"].tropical_longitude, moon) < 0.005    # 18 arcseconds, Meeus lunar theory limit


@pytest.mark.parametrize("utc", DATES)
@pytest.mark.parametrize("name,cls", [("Mercury", Mercury), ("Venus", Venus), ("Mars", Mars),
                                     ("Jupiter", Jupiter), ("Saturn", Saturn)])
def test_planets_match_vsop87(utc, name, cls):
    jd = ENGINE.julian_day(utc)
    pos = ENGINE.positions(jd.jd_ut, CFG)
    ref = _planet_longitude(cls, Epoch(jd.jd_tt))
    assert diff(pos[name].tropical_longitude, ref) < 0.01        # 36 arcseconds


# Published instants, UTC, to the nearest minute.
SOLAR_EVENTS = [
    (datetime(2000, 3, 20, 7, 35, tzinfo=timezone.utc), 0.0),      # March equinox
    (datetime(2000, 6, 21, 1, 48, tzinfo=timezone.utc), 90.0),     # June solstice
    (datetime(2020, 12, 21, 10, 2, tzinfo=timezone.utc), 270.0),   # December solstice
]


@pytest.mark.parametrize("utc,expected", SOLAR_EVENTS)
def test_sun_longitude_at_published_equinox_and_solstice(utc, expected):
    jd = ENGINE.julian_day(utc)
    sun = ENGINE.positions(jd.jd_ut, CFG)["Sun"].tropical_longitude
    # The Sun moves 0.0007 degrees per minute and the published time is rounded to a minute.
    assert diff(sun, expected) < 0.0015


LUNAR_EVENTS = [
    (datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc), 0.0),      # new moon
    (datetime(2000, 1, 21, 4, 40, tzinfo=timezone.utc), 180.0),    # full moon, total lunar eclipse
    (datetime(2017, 8, 21, 18, 30, tzinfo=timezone.utc), 0.0),     # new moon, total solar eclipse
]


@pytest.mark.parametrize("utc,expected", LUNAR_EVENTS)
def test_elongation_at_published_new_and_full_moon(utc, expected):
    jd = ENGINE.julian_day(utc)
    pos = ENGINE.positions(jd.jd_ut, CFG)
    elong = (pos["Moon"].tropical_longitude - pos["Sun"].tropical_longitude) % 360.0
    # Elongation changes 0.0085 degrees per minute.
    assert diff(elong, expected) < 0.012


def _ascendant_first_principles(jd_ut: float, lat: float, lon_east: float) -> float:
    epoch = Epoch(jd_ut)
    eps = float(true_obliquity(epoch))
    gast_deg = float(epoch.apparent_sidereal_time(true_obliquity(epoch), nutation_longitude(epoch))) * 360.0
    ramc = math.radians((gast_deg + lon_east) % 360.0)
    e, phi = math.radians(eps), math.radians(lat)
    asc = math.degrees(math.atan2(math.cos(ramc), -(math.sin(ramc) * math.cos(e) + math.tan(phi) * math.sin(e))))
    return asc % 360.0


PLACES = [(12.97194, 77.59369), (34.05223, -118.24368), (51.5074, -0.1278),
          (-33.8688, 151.2093), (8.5241, 76.9366), (64.1466, -21.9426)]


@pytest.mark.parametrize("utc", DATES[2:])
@pytest.mark.parametrize("lat,lon", PLACES)
def test_ascendant_matches_first_principles(utc, lat, lon):
    jd = ENGINE.julian_day(utc)
    _, asc_trop = ENGINE.ascendant(jd.jd_ut, lat, lon, CFG)
    assert diff(asc_trop, _ascendant_first_principles(jd.jd_ut, lat, lon)) < 0.01


def test_lahiri_value_and_ordering_of_ayanamshas():
    jd2000 = ENGINE.julian_day(datetime(2000, 1, 1, 0, 0, tzinfo=timezone.utc)).jd_ut
    lahiri = ENGINE.ayanamsha(jd2000, CFG)
    kp = ENGINE.ayanamsha(jd2000, CalculationConfig(ayanamsha="krishnamurti"))
    raman = ENGINE.ayanamsha(jd2000, CalculationConfig(ayanamsha="raman"))
    assert lahiri == pytest.approx(23.85, abs=0.01)          # 23 deg 51 min at 2000
    assert 0.08 < lahiri - kp < 0.11                         # about 6 arcminutes
    assert 1.40 < lahiri - raman < 1.50                      # about 1 deg 26 min
    jd2026 = ENGINE.julian_day(datetime(2026, 7, 1, 0, 0, tzinfo=timezone.utc)).jd_ut
    # The applied value includes nutation (up to 17 arcseconds either way), so the
    # precession rate is checked on the mean value. General precession is 50.29 arcsec per year.
    mean2000 = ENGINE.ayanamsha_mean(jd2000, CFG)
    rate = (ENGINE.ayanamsha_mean(jd2026, CFG) - mean2000) / 26.5 * 3600
    assert 50.2 < rate < 50.4
    assert abs(lahiri - mean2000) * 3600 < 18.0


@pytest.mark.parametrize("utc", DATES)
def test_sidereal_equals_tropical_minus_ayanamsha(utc):
    jd = ENGINE.julian_day(utc)
    ayan = ENGINE.ayanamsha(jd.jd_ut, CFG)
    for name, p in ENGINE.positions(jd.jd_ut, CFG).items():
        assert diff(p.tropical_longitude - ayan, p.longitude) < 0.0005, name
    sid, trop = ENGINE.ascendant(jd.jd_ut, 12.97, 77.59, CFG)
    assert diff(trop - ayan, sid) < 0.0005


def test_engine_uses_jpl_based_files_not_the_low_precision_fallback():
    jd = ENGINE.julian_day(DATES[4])
    ENGINE.positions(jd.jd_ut, CFG)
    assert ENGINE.describe()["model_used"] == "swiss_ephemeris_files_jpl_based"


def test_missing_data_files_fail_loudly(tmp_path):
    from jyotisha.ephemeris import EphemerisError
    bare = SwissEphemerisEngine(ephe_path=str(tmp_path))
    with pytest.raises(EphemerisError):
        bare.positions(ENGINE.julian_day(DATES[4]).jd_ut, CFG)
    # Restore the shared path for later tests.
    ENGINE.positions(ENGINE.julian_day(DATES[4]).jd_ut, CFG)


def test_julian_day_reference_values():
    j = ENGINE.julian_day(datetime(2000, 1, 1, 12, 0, tzinfo=timezone.utc))
    assert j.jd_ut == pytest.approx(2451545.0, abs=2e-5)
    assert 63.0 < j.delta_t_seconds < 64.5                  # Delta T at 2000 is about 63.8 s
    j2 = ENGINE.julian_day(datetime(1990, 1, 15, 1, 0, tzinfo=timezone.utc))
    assert j2.jd_ut == pytest.approx(2447906.5416667, abs=2e-5)
