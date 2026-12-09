"""Historical time zones, daylight saving gaps and folds."""
from datetime import date, datetime, time, timezone

import pytest

from jyotisha.geocoding import OfflineGazetteer, timezone_at
from jyotisha.timeres import (AmbiguousLocalTime, NonexistentLocalTime, UnknownTimezone,
                              resolve_local_time)


def test_modern_india_is_plus_0530():
    r = resolve_local_time(date(1990, 1, 15), time(6, 30), "Asia/Kolkata")
    assert r.utc_offset == "+05:30" and not r.dst_in_effect
    assert r.utc == datetime(1990, 1, 15, 1, 0, tzinfo=timezone.utc)


def test_india_wartime_offset_1943_is_not_the_modern_offset():
    r = resolve_local_time(date(1943, 6, 1), time(12, 0), "Asia/Kolkata")
    assert r.utc_offset == "+06:30"
    assert any("before 1970" in w for w in r.warnings)


def test_near_midnight_birth_rolls_back_the_utc_date():
    r = resolve_local_time(date(1990, 1, 15), time(0, 10), "Asia/Kolkata")
    assert r.utc == datetime(1990, 1, 14, 18, 40, tzinfo=timezone.utc)


def test_us_summer_birth_uses_daylight_time():
    r = resolve_local_time(date(2008, 7, 4), time(9, 0), "America/Los_Angeles")
    assert r.utc_offset == "-07:00" and r.dst_in_effect and r.zone_abbreviation == "PDT"
    w = resolve_local_time(date(2008, 12, 4), time(9, 0), "America/Los_Angeles")
    assert w.utc_offset == "-08:00" and not w.dst_in_effect


def test_us_year_round_war_time_1943():
    r = resolve_local_time(date(1943, 1, 15), time(12, 0), "America/New_York")
    assert r.utc_offset == "-04:00"


def test_nonexistent_time_in_spring_gap_is_rejected():
    with pytest.raises(NonexistentLocalTime):
        resolve_local_time(date(2021, 3, 14), time(2, 30), "America/Los_Angeles")


def test_repeated_hour_requires_a_choice():
    with pytest.raises(AmbiguousLocalTime) as exc:
        resolve_local_time(date(2021, 11, 7), time(1, 30), "America/Los_Angeles")
    assert [o["utc_offset"] for o in exc.value.options] == ["-07:00", "-08:00"]
    first = resolve_local_time(date(2021, 11, 7), time(1, 30), "America/Los_Angeles", fold=0)
    second = resolve_local_time(date(2021, 11, 7), time(1, 30), "America/Los_Angeles", fold=1)
    assert (second.utc - first.utc).total_seconds() == 3600


def test_local_mean_time_era_is_flagged():
    r = resolve_local_time(date(1850, 1, 1), time(12, 0), "America/Los_Angeles")
    assert r.zone_abbreviation == "LMT"
    assert any("local mean time" in w for w in r.warnings)


def test_unknown_zone():
    with pytest.raises(UnknownTimezone):
        resolve_local_time(date(2000, 1, 1), time(0, 0), "Mars/Olympus")


def test_seconds_precision_preserved():
    r = resolve_local_time(date(2000, 1, 1), time(5, 30, 27), "Asia/Kolkata")
    assert r.utc == datetime(2000, 1, 1, 0, 0, 27, tzinfo=timezone.utc)


def test_timezone_from_coordinates():
    assert timezone_at(12.97194, 77.59369) == "Asia/Kolkata"
    assert timezone_at(34.05223, -118.24368) == "America/Los_Angeles"
    assert timezone_at(51.5074, -0.1278) == "Europe/London"
    with pytest.raises(ValueError):
        timezone_at(91, 0)


def test_gazetteer_returns_candidates_not_a_silent_pick():
    g = OfflineGazetteer()
    many = g.search("Springfield")
    assert len(many) >= 3 and {p.admin1 for p in many} >= {"IL", "MO", "MA"}
    one = g.search("Bengaluru", "IN")
    assert one[0].timezone_id == "Asia/Kolkata" and abs(one[0].latitude - 12.97) < 0.05
    assert g.search("Bangalore", "IN")[0].name == "Bengaluru"   # alternate name
    assert g.search("Zzzzqqq") == []
    # Gazetteer zone must agree with the zone boundary polygons.
    for p in many + one:
        assert timezone_at(p.latitude, p.longitude) == p.timezone_id
