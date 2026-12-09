"""Transits. Current sidereal positions and upcoming sign changes of the slow planets.

Computed independently of the natal chart with the same engine and settings.
Transit facts are kept separate from natal facts and from Dasha periods.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from .config import CalculationConfig
from .ephemeris import EphemerisEngine
from .zodiac import RASHIS, nakshatra_of, rashi_of

SLOW = ("Saturn", "Jupiter", "Rahu")


def _signs(engine: EphemerisEngine, when: datetime, config: CalculationConfig) -> dict[str, float]:
    jd = engine.julian_day(when)
    return {n: p.longitude for n, p in engine.positions(jd.jd_ut, config).items()}


# Sign changes of the slow planets depend on the sky and the settings only, never on a birth chart.
# So one scan per UTC day and setting is shared by every request. Nothing personal is held here.
_SCANS: dict = {}


def _scan(engine: EphemerisEngine, config: CalculationConfig, start: datetime, days: float) -> list[tuple]:
    step = timedelta(days=5)
    t, prev = start, {n: int(lon // 30) for n, lon in _signs(engine, start, config).items() if n in SLOW}
    end, found = start + timedelta(days=days), []
    while t < end:
        t2 = t + step
        cur = _signs(engine, t2, config)
        for n in SLOW:
            s = int(cur[n] // 30)
            if s != prev[n]:
                lo, hi = t, t2
                for _ in range(14):                       # bisect to under a minute
                    mid = lo + (hi - lo) / 2
                    if int(_signs(engine, mid, config)[n] // 30) == prev[n]:
                        lo = mid
                    else:
                        hi = mid
                found.append((n, prev[n], s, hi))
                prev[n] = s
        t = t2
    return found


def _sky_ingresses(engine: EphemerisEngine, config: CalculationConfig, at: datetime, years: float) -> list[tuple]:
    day = at.replace(hour=0, minute=0, second=0, microsecond=0)
    key = (type(engine).__name__, config, day, years)
    if key not in _SCANS:
        if len(_SCANS) >= 16:
            _SCANS.pop(next(iter(_SCANS)))
        _SCANS[key] = _scan(engine, config, day, 365.25 * years + 2)
    return _SCANS[key]


def transits(engine: EphemerisEngine, config: CalculationConfig, natal_moon_sign: int, natal_lagna_sign: int,
             at: Optional[datetime] = None, years: float = 5.0) -> dict:
    at = (at or datetime.now(timezone.utc)).astimezone(timezone.utc)
    now = _signs(engine, at, config)
    positions = {}
    for name, lon in now.items():
        r, n = rashi_of(lon), nakshatra_of(lon)
        positions[name] = {
            "sign": r.name, "sign_number": r.number, "degrees_in_sign": r.degrees_in_rashi, "nakshatra": n.name,
            "house_from_moon": (r.index - natal_moon_sign) % 12 + 1,
            "house_from_lagna": (r.index - natal_lagna_sign) % 12 + 1,
        }

    end = at + timedelta(days=365.25 * years)
    ingresses = [{"planet": n, "enters": RASHIS[s][0], "leaves": RASHIS[prev][0], "at": when.isoformat(timespec="minutes"),
                  "house_from_moon": (s - natal_moon_sign) % 12 + 1, "house_from_lagna": (s - natal_lagna_sign) % 12 + 1}
                 for n, prev, s, when in _sky_ingresses(engine, config, at, years) if at < when <= end]
    ingresses.sort(key=lambda x: x["at"])

    sat_from_moon = positions["Saturn"]["house_from_moon"]
    phase = {12: "first phase (Saturn in the 12th from the Moon)", 1: "second phase (Saturn over the natal Moon sign)",
             2: "third phase (Saturn in the 2nd from the Moon)"}.get(sat_from_moon)
    return {
        "at": at.isoformat(timespec="seconds"),
        "positions": positions,
        "ingresses": ingresses,
        "sade_sati": {"active": phase is not None, "phase": phase,
                      "definition": "Sade Sati is Saturn's transit through the 12th, 1st and 2nd signs from the natal Moon."},
    }
