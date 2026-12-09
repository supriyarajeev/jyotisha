"""Full chart bundle. One call computes every fact the interface and the consultation engine use."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from .analysis import analyse
from .birth import BirthInput, calculate_birth_identity
from .config import CalculationConfig
from .dasha import running, upcoming, vimshottari
from .ephemeris import EphemerisEngine, SwissEphemerisEngine
from .rules import evaluate
from .transits import transits
from .vargas import all_vargas


def build_bundle(birth: BirthInput, config: Optional[CalculationConfig] = None,
                 engine: Optional[EphemerisEngine] = None, now: Optional[datetime] = None,
                 outlook_years: float = 5.0) -> dict:
    config = config or CalculationConfig()
    engine = engine or SwissEphemerisEngine()
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    record = calculate_birth_identity(birth, config, engine)
    facts = analyse(record)
    longitudes = {"Lagna": record.lagna.longitude, **{n: p.longitude for n, p in record.grahas.items()}}
    dasha = vimshottari(record.grahas["Moon"].longitude, datetime.fromisoformat(record.resolved_time["utc"]),
                        config.dasha_year_days)
    return {
        "record": record.to_dict(),
        "analysis": facts,
        "vargas": all_vargas(longitudes),
        "dasha": dasha,
        "running": running(dasha, now),
        "upcoming": upcoming(dasha, now, outlook_years),
        "rules": evaluate(facts),
        "transits": transits(engine, config, record.grahas["Moon"].rashi_number - 1, record.lagna.rashi_number - 1,
                             now, outlook_years),
        "as_of": now.isoformat(timespec="seconds"),
    }
