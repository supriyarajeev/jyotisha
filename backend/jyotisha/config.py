"""Calculation conventions. Every value here is visible to the user and part of the fingerprint.

See CALCULATION_CONVENTIONS.md at the repository root. Changing a default here
requires a matching change in that document.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

AYANAMSHAS = ("lahiri", "krishnamurti", "raman")
NODE_TYPES = ("mean", "true")
HOUSE_SYSTEMS = ("whole_sign",)


@dataclass(frozen=True)
class CalculationConfig:
    tradition: str = "south_indian_parashari"
    zodiac: str = "sidereal"
    ayanamsha: str = "lahiri"
    node_type: str = "mean"
    house_system: str = "whole_sign"
    position_type: str = "apparent_geocentric"
    # Recorded now so the fingerprint is stable when the Dasha engine (Phase 4) arrives.
    dasha_year_days: float = 365.25

    def __post_init__(self) -> None:
        if self.ayanamsha not in AYANAMSHAS:
            raise ValueError(f"Unsupported ayanamsha {self.ayanamsha!r}. Choose one of {AYANAMSHAS}")
        if self.node_type not in NODE_TYPES:
            raise ValueError(f"Unsupported node type {self.node_type!r}. Choose one of {NODE_TYPES}")
        if self.house_system not in HOUSE_SYSTEMS:
            raise ValueError(f"Unsupported house system {self.house_system!r}")
        if self.zodiac != "sidereal":
            raise ValueError("Only the sidereal zodiac is supported")

    def to_dict(self) -> dict:
        return asdict(self)
