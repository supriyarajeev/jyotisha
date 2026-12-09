"""Local civil birth time to UTC, using the IANA time zone database.

Rules
1. The zone offset in force on the birth date is used, never the present day offset.
2. A local time that never existed (daylight saving gap) is rejected.
3. A local time that happened twice (daylight saving fold) is rejected until the
   caller says which occurrence is meant.
4. Nothing is guessed silently. Uncertainty is returned as warnings.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# The IANA database only promises accuracy before 1970 for the reference city of each zone.
IANA_RELIABLE_FROM_YEAR = 1970


class TimeResolutionError(ValueError):
    """Base class. The caller must ask the user to clarify."""


class NonexistentLocalTime(TimeResolutionError):
    pass


class AmbiguousLocalTime(TimeResolutionError):
    def __init__(self, message: str, options: list[dict]):
        super().__init__(message)
        self.options = options


class UnknownTimezone(TimeResolutionError):
    pass


@dataclass(frozen=True)
class ResolvedTime:
    local_iso: str
    timezone_id: str
    utc_offset_seconds: int
    utc_offset: str
    zone_abbreviation: str
    dst_in_effect: bool
    utc: datetime
    fold: int
    warnings: tuple[str, ...] = field(default_factory=tuple)


def _fmt_offset(seconds: int) -> str:
    sign = "+" if seconds >= 0 else "-"
    s = abs(seconds)
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{sign}{h:02d}:{m:02d}" + (f":{sec:02d}" if sec else "")


def resolve_local_time(
    birth_date: date,
    birth_time: time,
    timezone_id: str,
    fold: Optional[int] = None,
) -> ResolvedTime:
    try:
        zone = ZoneInfo(timezone_id)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise UnknownTimezone(f"Unknown IANA time zone {timezone_id!r}") from exc

    naive = datetime.combine(birth_date, birth_time)
    first = naive.replace(tzinfo=zone, fold=0)
    second = naive.replace(tzinfo=zone, fold=1)
    off_first = first.utcoffset()
    off_second = second.utcoffset()

    chosen = first
    if off_first != off_second:
        # Either a gap (time never existed) or a fold (time happened twice).
        round_trip = first.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None)
        if round_trip != naive:
            raise NonexistentLocalTime(
                f"{naive.isoformat()} did not exist in {timezone_id}. "
                "Clocks jumped forward across this time. Please check the birth time."
            )
        if fold is None:
            options = [
                {"fold": 0, "utc_offset": _fmt_offset(int(off_first.total_seconds())),
                 "abbreviation": first.tzname(), "description": "first occurrence, before clocks went back"},
                {"fold": 1, "utc_offset": _fmt_offset(int(off_second.total_seconds())),
                 "abbreviation": second.tzname(), "description": "second occurrence, after clocks went back"},
            ]
            raise AmbiguousLocalTime(
                f"{naive.isoformat()} happened twice in {timezone_id} because clocks went back. "
                "Choose which occurrence applies.",
                options,
            )
        if fold not in (0, 1):
            raise TimeResolutionError("fold must be 0 or 1")
        chosen = second if fold == 1 else first

    offset = chosen.utcoffset()
    assert offset is not None
    warnings: list[str] = []
    if birth_date.year < IANA_RELIABLE_FROM_YEAR:
        warnings.append(
            f"Birth year is before {IANA_RELIABLE_FROM_YEAR}. The IANA database is only reliable "
            "this far back for the reference city of the zone. Local practice at the actual "
            "birthplace may have differed. Verify the UTC offset shown."
        )
    if chosen.tzname() == "LMT":
        warnings.append(
            "This date falls before standard time was adopted. The offset used is the local mean "
            "time of the zone reference city, not of the birthplace."
        )
    if birth_time.second == 0 and birth_time.microsecond == 0 and birth_time.minute % 5 == 0:
        warnings.append(
            "Birth time is a round number of minutes. Recorded birth times are often rounded. "
            "The Lagna moves about 1 degree every 4 minutes."
        )

    return ResolvedTime(
        local_iso=naive.isoformat(),
        timezone_id=timezone_id,
        utc_offset_seconds=int(offset.total_seconds()),
        utc_offset=_fmt_offset(int(offset.total_seconds())),
        zone_abbreviation=chosen.tzname() or "",
        dst_in_effect=bool(chosen.dst() and chosen.dst() != timedelta(0)),
        utc=chosen.astimezone(timezone.utc),
        fold=chosen.fold,
        warnings=tuple(warnings),
    )
