"""Ephemeris adapter interface.

The rest of the engine depends only on this interface, so the astronomical
backend can be replaced (see LICENSING.md) without touching Jyotisha logic.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from ..config import CalculationConfig

GRAHAS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")


@dataclass(frozen=True)
class BodyPosition:
    longitude: float          # sidereal ecliptic longitude, degrees, 0 to 360
    latitude: float           # ecliptic latitude, degrees
    speed: float              # degrees per day in longitude
    tropical_longitude: float


@dataclass(frozen=True)
class JulianDay:
    jd_ut: float              # Julian Day in Universal Time (UT1)
    jd_tt: float              # Julian Day in Terrestrial Time
    delta_t_seconds: float


class EphemerisError(RuntimeError):
    pass


class EphemerisEngine(ABC):
    @abstractmethod
    def describe(self) -> dict: ...

    @abstractmethod
    def julian_day(self, utc: datetime) -> JulianDay: ...

    @abstractmethod
    def ayanamsha(self, jd_ut: float, config: CalculationConfig) -> float: ...

    @abstractmethod
    def ayanamsha_mean(self, jd_ut: float, config: CalculationConfig) -> float: ...

    @abstractmethod
    def positions(self, jd_ut: float, config: CalculationConfig) -> dict[str, BodyPosition]: ...

    @abstractmethod
    def ascendant(self, jd_ut: float, latitude: float, longitude: float,
                  config: CalculationConfig) -> tuple[float, float]:
        """Return (sidereal ascendant, tropical ascendant) in degrees."""
