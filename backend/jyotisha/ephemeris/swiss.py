"""Swiss Ephemeris adapter (pyswisseph).

Licensing. Swiss Ephemeris is dual licensed (AGPL or a paid Professional
License from Astrodienst). See LICENSING.md before distributing.

Precision policy. The engine requires the compressed JPL based data files
(.se1). If they are missing, Swiss Ephemeris would quietly fall back to the
lower precision Moshier model. This adapter refuses to do that unless
allow_moshier is set, and it always reports which model produced the numbers.
"""
from __future__ import annotations

import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import swisseph as swe

from ..config import CalculationConfig
from .base import BodyPosition, EphemerisEngine, EphemerisError, JulianDay

_DEFAULT_EPHE_PATH = Path(__file__).resolve().parents[2] / "ephe"

_SID_MODES = {
    "lahiri": swe.SIDM_LAHIRI,
    "krishnamurti": swe.SIDM_KRISHNAMURTI,
    "raman": swe.SIDM_RAMAN,
}

_BODIES = {
    "Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN,
}

# pyswisseph keeps global state (ephemeris path, sidereal mode). One lock guards it.
_LOCK = threading.RLock()


class SwissEphemerisEngine(EphemerisEngine):
    name = "swiss_ephemeris"

    def __init__(self, ephe_path: Optional[str] = None, allow_moshier: bool = False) -> None:
        self.ephe_path = str(ephe_path or os.environ.get("JYOTISHA_EPHE_PATH") or _DEFAULT_EPHE_PATH)
        self.allow_moshier = allow_moshier
        self._model_used = "unknown"

    def describe(self) -> dict:
        files = sorted(p.name for p in Path(self.ephe_path).glob("*.se1")) if Path(self.ephe_path).is_dir() else []
        return {
            "engine": self.name,
            "library_version": swe.version,
            "binding": "pyswisseph",
            "data_files": files,
            "model_used": self._model_used,
        }

    def julian_day(self, utc: datetime) -> JulianDay:
        if utc.tzinfo is None:
            raise EphemerisError("A timezone aware UTC datetime is required")
        u = utc.astimezone(timezone.utc)
        seconds = u.second + u.microsecond / 1e6
        with _LOCK:
            jd_tt, jd_ut = swe.utc_to_jd(u.year, u.month, u.day, u.hour, u.minute, seconds, swe.GREG_CAL)
        return JulianDay(jd_ut=jd_ut, jd_tt=jd_tt, delta_t_seconds=(jd_tt - jd_ut) * 86400.0)

    def _prepare(self, config: CalculationConfig) -> None:
        swe.set_ephe_path(self.ephe_path)
        swe.set_sid_mode(_SID_MODES[config.ayanamsha], 0, 0)

    def _check_model(self, retflag: int) -> None:
        if retflag & swe.FLG_SWIEPH:
            self._model_used = "swiss_ephemeris_files_jpl_based"
        elif retflag & swe.FLG_MOSEPH:
            self._model_used = "moshier_analytic_lower_precision"
            if not self.allow_moshier:
                raise EphemerisError(
                    "Swiss Ephemeris data files were not found for this date, and the lower "
                    f"precision Moshier fallback is disabled. Looked in {self.ephe_path}"
                )
        elif retflag & swe.FLG_JPLEPH:
            self._model_used = "jpl_file"

    def ayanamsha(self, jd_ut: float, config: CalculationConfig) -> float:
        """Ayanamsha as applied to the positions. Includes nutation in longitude."""
        with _LOCK:
            self._prepare(config)
            _, value = swe.get_ayanamsa_ex_ut(jd_ut, swe.FLG_SWIEPH)
        return value

    def ayanamsha_mean(self, jd_ut: float, config: CalculationConfig) -> float:
        """Mean ayanamsha, without nutation. Many programs display this value."""
        with _LOCK:
            self._prepare(config)
            _, value = swe.get_ayanamsa_ex_ut(jd_ut, swe.FLG_SWIEPH | swe.FLG_NONUT)
        return value

    def positions(self, jd_ut: float, config: CalculationConfig) -> dict[str, BodyPosition]:
        trop_flags = swe.FLG_SWIEPH | swe.FLG_SPEED
        sid_flags = trop_flags | swe.FLG_SIDEREAL
        out: dict[str, BodyPosition] = {}
        with _LOCK:
            self._prepare(config)
            try:
                for name, body in _BODIES.items():
                    sid, ret = swe.calc_ut(jd_ut, body, sid_flags)
                    self._check_model(ret)
                    trop, _ = swe.calc_ut(jd_ut, body, trop_flags)
                    out[name] = BodyPosition(sid[0] % 360.0, sid[1], sid[3], trop[0] % 360.0)
                node = swe.MEAN_NODE if config.node_type == "mean" else swe.TRUE_NODE
                sid, _ = swe.calc_ut(jd_ut, node, sid_flags)
                trop, _ = swe.calc_ut(jd_ut, node, trop_flags)
            except swe.Error as exc:
                raise EphemerisError(str(exc)) from exc
        out["Rahu"] = BodyPosition(sid[0] % 360.0, sid[1], sid[3], trop[0] % 360.0)
        # Ketu is exactly opposite Rahu by definition.
        out["Ketu"] = BodyPosition((sid[0] + 180.0) % 360.0, -sid[1], sid[3], (trop[0] + 180.0) % 360.0)
        return out

    def ascendant(self, jd_ut: float, latitude: float, longitude: float,
                  config: CalculationConfig) -> tuple[float, float]:
        if abs(latitude) >= 90.0:
            raise EphemerisError("The ascendant is undefined at the poles")
        with _LOCK:
            self._prepare(config)
            try:
                _, ascmc_sid = swe.houses_ex(jd_ut, latitude, longitude, b"W", swe.FLG_SIDEREAL)
                _, ascmc_trop = swe.houses_ex(jd_ut, latitude, longitude, b"W", 0)
            except swe.Error as exc:
                raise EphemerisError(str(exc)) from exc
        return ascmc_sid[0] % 360.0, ascmc_trop[0] % 360.0
