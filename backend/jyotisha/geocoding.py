"""Birthplace resolution behind a provider interface.

The default provider is fully offline (GeoNames city gazetteer through the
geonamescache package, cities with population above 15000). Birth data never
leaves the machine. An online provider can be added by implementing Geocoder.

A place name is never resolved silently. The caller receives candidates and
the user confirms one. Latitude and longitude can also be entered directly.
"""
from __future__ import annotations

import unicodedata
from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Optional, Protocol


@dataclass(frozen=True)
class Place:
    name: str
    country_code: str
    admin1: str
    latitude: float
    longitude: float
    timezone_id: str
    population: int
    source: str
    source_id: str
    country_name: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class Geocoder(Protocol):
    def search(self, query: str, country_code: Optional[str] = None, limit: int = 10) -> list[Place]: ...


def _norm(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold().strip()


class OfflineGazetteer:
    """GeoNames cities, searched locally.

    Match order is exact name, then exact alternate name, then name prefix.
    Within each group larger cities come first. Prefix matching exists for
    type ahead search. The user still confirms one candidate.
    """

    source = "geonames_offline"

    def __init__(self) -> None:
        import geonamescache

        gc = geonamescache.GeonamesCache()
        countries = {code: c["name"] for code, c in gc.get_countries().items()}
        self._entries: list[tuple[str, frozenset[str], Place]] = []
        for gid, c in gc.get_cities().items():
            place = Place(
                name=c["name"], country_code=c["countrycode"], admin1=c.get("admin1code", ""),
                latitude=float(c["latitude"]), longitude=float(c["longitude"]),
                timezone_id=c["timezone"], population=int(c.get("population", 0)),
                source=self.source, source_id=str(gid),
                country_name=countries.get(c["countrycode"], c["countrycode"]),
            )
            alts = frozenset(_norm(a) for a in c.get("alternatenames", ()))
            self._entries.append((_norm(c["name"]), alts, place))

    def search(self, query: str, country_code: Optional[str] = None, limit: int = 10,
               prefix: bool = False) -> list[Place]:
        q = _norm(query.split(",")[0])
        if not q:
            return []
        cc = country_code.upper() if country_code else None
        exact: list[Place] = []
        alternate: list[Place] = []
        starts: list[Place] = []
        for name, alts, place in self._entries:
            if cc and place.country_code != cc:
                continue
            if name == q:
                exact.append(place)
            elif q in alts:
                alternate.append(place)
            elif prefix and len(q) >= 2 and name.startswith(q):
                starts.append(place)
        for group in (exact, alternate, starts):
            group.sort(key=lambda p: -p.population)
        return (exact + alternate + starts)[:limit]


@lru_cache(maxsize=1)
def _tz_finder():
    from timezonefinder import TimezoneFinder

    return TimezoneFinder()


def timezone_at(latitude: float, longitude: float) -> Optional[str]:
    """IANA zone for coordinates, from zone boundary polygons. Offline."""
    if not (-90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0):
        raise ValueError("Latitude must be within 90 and longitude within 180 degrees")
    return _tz_finder().timezone_at(lat=latitude, lng=longitude)
