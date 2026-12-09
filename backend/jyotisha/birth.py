"""Birth identity calculation. The single entry point for Phase 2.

Input is a date, a local civil time and a confirmed place. Output is a
CalculationRecord that carries every fact, every convention and a fingerprint
from which the chart can be reproduced exactly.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, time, timezone
from typing import Optional

from . import __version__
from .config import CalculationConfig
from .ephemeris import GRAHAS, EphemerisEngine, SwissEphemerisEngine
from .geocoding import timezone_at
from .timeres import ResolvedTime, resolve_local_time
from .zodiac import format_dms, nakshatra_of, rashi_of, whole_sign_house

# A point this close to a boundary can flip with a small birth time error.
LAGNA_BOUNDARY_WARN_DEG = 1.0
MOON_BOUNDARY_WARN_DEG = 0.25   # the Moon covers this in roughly 30 minutes


@dataclass(frozen=True)
class BirthInput:
    birth_date: date
    birth_time: time
    latitude: float
    longitude: float
    place_name: str = ""
    timezone_id: Optional[str] = None   # derived from coordinates when omitted
    fold: Optional[int] = None          # only for a repeated daylight saving hour


@dataclass(frozen=True)
class PointResult:
    name: str
    longitude: float
    longitude_dms: str
    rashi: str
    rashi_english: str
    rashi_number: int
    rashi_lord: str
    degrees_in_rashi: float
    degrees_in_rashi_dms: str
    nakshatra: str
    nakshatra_number: int
    nakshatra_lord: str
    pada: int
    house: int
    retrograde: Optional[bool]
    speed_deg_per_day: Optional[float]
    latitude: Optional[float]
    tropical_longitude: float


@dataclass(frozen=True)
class CalculationRecord:
    fingerprint: str
    software_version: str
    calculated_at_utc: str
    input: dict
    resolved_time: dict
    julian_day_ut: float
    julian_day_tt: float
    delta_t_seconds: float
    config: dict
    ephemeris: dict
    ayanamsha_degrees: float
    ayanamsha_dms: str
    ayanamsha_mean_degrees: float
    ayanamsha_mean_dms: str
    lagna: PointResult
    grahas: dict[str, PointResult]
    birth_identity: dict
    moon_nakshatra_detail: dict
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _point(name: str, lon: float, trop: float, lagna_rashi_index: int,
           speed: Optional[float] = None, lat: Optional[float] = None) -> PointResult:
    r = rashi_of(lon)
    n = nakshatra_of(lon)
    retro: Optional[bool]
    if name in ("Rahu", "Ketu"):
        retro = None if speed is None else speed < 0
    elif name in ("Sun", "Moon", "Lagna"):
        retro = None if name == "Lagna" else False
    else:
        retro = None if speed is None else speed < 0
    return PointResult(
        name=name, longitude=lon, longitude_dms=format_dms(lon),
        rashi=r.name, rashi_english=r.english, rashi_number=r.number, rashi_lord=r.lord,
        degrees_in_rashi=r.degrees_in_rashi, degrees_in_rashi_dms=format_dms(r.degrees_in_rashi),
        nakshatra=n.name, nakshatra_number=n.number, nakshatra_lord=n.lord, pada=n.pada,
        house=whole_sign_house(r.index, lagna_rashi_index),
        retrograde=retro, speed_deg_per_day=speed, latitude=lat, tropical_longitude=trop,
    )


def _fingerprint(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def calculate_birth_identity(
    birth: BirthInput,
    config: Optional[CalculationConfig] = None,
    engine: Optional[EphemerisEngine] = None,
) -> CalculationRecord:
    config = config or CalculationConfig()
    engine = engine or SwissEphemerisEngine()
    warnings: list[str] = []

    if not (-90.0 < birth.latitude < 90.0 and -180.0 <= birth.longitude <= 180.0):
        raise ValueError("Latitude must be strictly within 90 and longitude within 180 degrees")

    derived_tz = timezone_at(birth.latitude, birth.longitude)
    tz_id = birth.timezone_id or derived_tz
    if tz_id is None:
        raise ValueError("No time zone could be determined for these coordinates. Supply timezone_id.")
    if birth.timezone_id and derived_tz and birth.timezone_id != derived_tz:
        warnings.append(
            f"Supplied time zone {birth.timezone_id} differs from the zone found for the "
            f"coordinates ({derived_tz}). The supplied zone was used."
        )

    if tz_id.startswith("Etc/"):
        warnings.append(
            f"No country time zone covers these coordinates, so a zone based on longitude alone ({tz_id}) was used. "
            "Check that the UTC offset shown matches the clocks used at the birthplace."
        )

    resolved: ResolvedTime = resolve_local_time(birth.birth_date, birth.birth_time, tz_id, birth.fold)
    warnings.extend(resolved.warnings)

    jd = engine.julian_day(resolved.utc)
    ayan = engine.ayanamsha(jd.jd_ut, config)
    ayan_mean = engine.ayanamsha_mean(jd.jd_ut, config)
    bodies = engine.positions(jd.jd_ut, config)
    asc_sid, asc_trop = engine.ascendant(jd.jd_ut, birth.latitude, birth.longitude, config)

    lagna_rashi = rashi_of(asc_sid)
    lagna = _point("Lagna", asc_sid, asc_trop, lagna_rashi.index)
    grahas = {
        name: _point(name, bodies[name].longitude, bodies[name].tropical_longitude,
                     lagna_rashi.index, bodies[name].speed, bodies[name].latitude)
        for name in GRAHAS
    }

    moon_lon = bodies["Moon"].longitude
    moon_nak = nakshatra_of(moon_lon)
    moon_rashi = rashi_of(moon_lon)

    edge = min(lagna_rashi.degrees_in_rashi, lagna_rashi.degrees_to_next_rashi)
    if edge < LAGNA_BOUNDARY_WARN_DEG:
        warnings.append(
            f"The Lagna is {edge:.3f} degrees from a sign boundary. A birth time error of about "
            f"{edge * 4:.1f} minutes would change the Lagna sign and every house."
        )
    nak_edge = min(moon_nak.arc_in_nakshatra, moon_nak.arc_remaining)
    if nak_edge < MOON_BOUNDARY_WARN_DEG:
        warnings.append(
            f"The Moon is {nak_edge:.3f} degrees from a Nakshatra boundary. A small birth time "
            "error or a different ayanamsha could change the Janma Nakshatra."
        )
    rashi_edge = min(moon_rashi.degrees_in_rashi, moon_rashi.degrees_to_next_rashi)
    if rashi_edge < MOON_BOUNDARY_WARN_DEG:
        warnings.append(
            f"The Moon is {rashi_edge:.3f} degrees from a sign boundary. The Janma Rashi is sensitive "
            "to birth time and ayanamsha."
        )

    input_dict = {
        "birth_date": birth.birth_date.isoformat(),
        "birth_time": birth.birth_time.isoformat(),
        "latitude": birth.latitude,
        "longitude": birth.longitude,
        "place_name": birth.place_name,
        "timezone_id": tz_id,
        "fold": resolved.fold,
    }
    ephem = engine.describe()
    fingerprint = _fingerprint({
        "input": {k: v for k, v in input_dict.items() if k != "place_name"},
        "config": config.to_dict(),
        "ephemeris": {k: ephem[k] for k in ("engine", "library_version", "model_used")},
        "software_version": __version__,
    })

    return CalculationRecord(
        fingerprint=fingerprint,
        software_version=__version__,
        calculated_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        input=input_dict,
        resolved_time={
            "local": resolved.local_iso,
            "timezone_id": resolved.timezone_id,
            "utc_offset": resolved.utc_offset,
            "utc_offset_seconds": resolved.utc_offset_seconds,
            "zone_abbreviation": resolved.zone_abbreviation,
            "dst_in_effect": resolved.dst_in_effect,
            "utc": resolved.utc.isoformat(),
        },
        julian_day_ut=jd.jd_ut,
        julian_day_tt=jd.jd_tt,
        delta_t_seconds=jd.delta_t_seconds,
        config=config.to_dict(),
        ephemeris=ephem,
        ayanamsha_degrees=ayan,
        ayanamsha_dms=format_dms(ayan),
        ayanamsha_mean_degrees=ayan_mean,
        ayanamsha_mean_dms=format_dms(ayan_mean),
        lagna=lagna,
        grahas=grahas,
        birth_identity={
            "janma_rashi": moon_rashi.name,
            "janma_rashi_english": moon_rashi.english,
            "janma_nakshatra": moon_nak.name,
            "nakshatra_pada": moon_nak.pada,
            "nakshatra_lord": moon_nak.lord,
            "lagna": lagna.rashi,
            "lagna_english": lagna.rashi_english,
            "lagna_degrees": lagna.degrees_in_rashi_dms,
        },
        moon_nakshatra_detail={
            "arc_in_nakshatra_deg": moon_nak.arc_in_nakshatra,
            "arc_remaining_deg": moon_nak.arc_remaining,
            "fraction_remaining": moon_nak.fraction_remaining,
            "degrees_to_next_pada": moon_nak.degrees_to_next_pada,
            "degrees_to_next_nakshatra": moon_nak.degrees_to_next_nakshatra,
        },
        warnings=warnings,
    )
