"""Vimshottari Dasha. Mahadasha, Antardasha and Pratyantardasha.

All proportions use exact rational arithmetic. Every boundary is a single
value shared by the period that ends there and the period that starts there,
so gaps and overlaps cannot occur. See CALCULATION_CONVENTIONS.md section 9.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from fractions import Fraction
from math import floor
from typing import Optional

from .zodiac import NAKSHATRA_SPAN, NAKSHATRAS

ORDER = (("Ketu", 7), ("Venus", 20), ("Sun", 6), ("Moon", 10), ("Mars", 7),
         ("Rahu", 18), ("Jupiter", 16), ("Saturn", 19), ("Mercury", 17))
TOTAL_YEARS = 120
assert sum(y for _, y in ORDER) == TOTAL_YEARS
YEARS = dict(ORDER)


def _at(birth_utc: datetime, days: Fraction) -> datetime:
    micro = round(days * 86400 * 1_000_000)
    return birth_utc + timedelta(microseconds=int(micro))


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).isoformat(timespec="seconds")


def vimshottari(moon_longitude: float, birth_utc: datetime, year_days: float = 365.25) -> dict:
    """Full 120 year cycle starting at the Mahadasha running at birth."""
    if birth_utc.tzinfo is None:
        raise ValueError("birth_utc must be timezone aware")
    lon = Fraction(moon_longitude) % 360
    nak_index = floor(lon / NAKSHATRA_SPAN)
    within = lon - nak_index * NAKSHATRA_SPAN
    elapsed_fraction = within / NAKSHATRA_SPAN
    start = nak_index % 9
    yd = Fraction(str(year_days))

    first_lord, first_years = ORDER[start]
    balance_years = (1 - elapsed_fraction) * first_years
    cursor = -(elapsed_fraction * first_years * yd)      # days relative to birth, zero or negative

    mahadashas = []
    for k in range(9):
        md_lord, md_years = ORDER[(start + k) % 9]
        md_len = md_years * yd
        md = {"level": 1, "lord": md_lord, "years": md_years,
              "start": _iso(_at(birth_utc, cursor)), "end": _iso(_at(birth_utc, cursor + md_len)),
              "antardashas": []}
        a = cursor
        for j in range(9):
            ad_lord, ad_years = ORDER[(start + k + j) % 9]
            ad_len = md_len * ad_years / TOTAL_YEARS
            ad = {"level": 2, "lord": ad_lord, "start": _iso(_at(birth_utc, a)),
                  "end": _iso(_at(birth_utc, a + ad_len)), "pratyantardashas": []}
            p = a
            for m in range(9):
                pd_lord, pd_years = ORDER[(start + k + j + m) % 9]
                pd_len = ad_len * pd_years / TOTAL_YEARS
                ad["pratyantardashas"].append({"level": 3, "lord": pd_lord, "start": _iso(_at(birth_utc, p)),
                                               "end": _iso(_at(birth_utc, p + pd_len))})
                p += pd_len
            md["antardashas"].append(ad)
            a += ad_len
        mahadashas.append(md)
        cursor += md_len

    balance_days = balance_years * yd
    by = floor(balance_years)
    rem_months = (balance_years - by) * 12
    bm = floor(rem_months)
    bd = floor((rem_months - bm) * 30)
    return {
        "system": "vimshottari",
        "year_days": float(yd),
        "boundary_convention": "Instants in UTC. A period includes its start instant and excludes its end instant.",
        "birth_nakshatra": NAKSHATRAS[nak_index][0],
        "starting_lord": first_lord,
        "balance_at_birth": {
            "lord": first_lord,
            "fraction_remaining": float(1 - elapsed_fraction),
            "years": float(balance_years),
            "days": float(balance_days),
            "as_years_months_days": [by, bm, bd],
        },
        "birth": _iso(birth_utc),
        "mahadashas": mahadashas,
    }


def _parse(s: str) -> datetime:
    return datetime.fromisoformat(s)


def running(dasha: dict, at: Optional[datetime] = None) -> Optional[dict]:
    """The Mahadasha, Antardasha and Pratyantardasha in force at an instant."""
    at = (at or datetime.now(timezone.utc)).astimezone(timezone.utc)
    for md in dasha["mahadashas"]:
        if _parse(md["start"]) <= at < _parse(md["end"]):
            for ad in md["antardashas"]:
                if _parse(ad["start"]) <= at < _parse(ad["end"]):
                    for pd in ad["pratyantardashas"]:
                        if _parse(pd["start"]) <= at < _parse(pd["end"]):
                            return {"at": _iso(at),
                                    "mahadasha": {k: md[k] for k in ("lord", "start", "end")},
                                    "antardasha": {k: ad[k] for k in ("lord", "start", "end")},
                                    "pratyantardasha": dict(pd)}
    return None


def upcoming(dasha: dict, at: Optional[datetime] = None, years: float = 5.0, level: int = 2) -> list[dict]:
    """Periods of the given level that overlap the window from `at` to `at` plus `years`."""
    at = (at or datetime.now(timezone.utc)).astimezone(timezone.utc)
    until = at + timedelta(days=years * dasha["year_days"])
    out = []
    for md in dasha["mahadashas"]:
        for ad in md["antardashas"]:
            items = [ad] if level == 2 else ad["pratyantardashas"]
            for it in items:
                s, e = _parse(it["start"]), _parse(it["end"])
                if e > at and s < until:
                    row = {"mahadasha": md["lord"], "antardasha": ad["lord"], "start": it["start"], "end": it["end"],
                           "is_current": s <= at < e}
                    if level == 3:
                        row["pratyantardasha"] = it["lord"]
                    out.append(row)
    return out
