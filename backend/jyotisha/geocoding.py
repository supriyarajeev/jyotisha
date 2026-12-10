"""Birthplace resolution behind a provider interface.

The default provider is fully offline (GeoNames city gazetteer through the
geonamescache package, cities with population above 15000). Birth data never
leaves the machine. An online provider can be added by implementing Geocoder.

A place name is never resolved silently. The caller receives candidates and
the user confirms one. Latitude and longitude can also be entered directly.
"""
from __future__ import annotations

import unicodedata
from dataclasses import asdict, dataclass, replace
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
    admin1_name: str = ""        # state, province or region in words, where the GeoNames data gives one. Never guessed
    label: str = ""              # "City, State or Province, Country", for showing to a person. Not used in any calculation

    def to_dict(self) -> dict:
        return asdict(self)


class Geocoder(Protocol):
    def search(self, query: str, country_code: Optional[str] = None, limit: int = 10) -> list[Place]: ...


def _label(shown: str, place: "Place") -> str:
    """City, then state or province, then country. A part that is missing, or that only repeats the city, is left out."""
    parts = [shown]
    if place.admin1_name and _norm(place.admin1_name) != _norm(shown):
        parts.append(place.admin1_name)
    if place.country_name and _norm(place.country_name) != _norm(shown):
        parts.append(place.country_name)
    return ", ".join(parts)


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
        countries = {code: c["name"].strip() for code, c in gc.get_countries().items()}
        # Names of United States states, so that "California" is understood beside the code CA.
        import json
        from pathlib import Path
        named = json.loads((Path(__file__).parent / "data_admin1.json").read_text(encoding="utf-8"))
        self._regions = {tuple(k.split(".", 1)): v for k, v in named.items()}
        self._regions.update({("US", code): st["name"] for code, st in gc.get_us_states().items()})
        self._entries: list[tuple[str, frozenset[str], Place]] = []
        self._alt_names: dict[str, tuple[str, ...]] = {}
        for gid, c in gc.get_cities().items():
            place = Place(
                name=c["name"], country_code=c["countrycode"], admin1=c.get("admin1code", ""),
                latitude=float(c["latitude"]), longitude=float(c["longitude"]),
                timezone_id=c["timezone"], population=int(c.get("population", 0)),
                source=self.source, source_id=str(gid),
                country_name=countries.get(c["countrycode"], c["countrycode"]),
                admin1_name=self._regions.get((c["countrycode"], c.get("admin1code", "")), ""),
            )
            place = replace(place, label=_label(place.name, place))
            alts = frozenset(_norm(a) for a in c.get("alternatenames", ()))
            self._alt_names[str(gid)] = tuple(c.get("alternatenames", ()))
            self._entries.append((_norm(c["name"]), alts, place))

    def search(self, query: str, country_code: Optional[str] = None, limit: int = 10,
               prefix: bool = False) -> list[Place]:
        """Cities matching the text. A region or country after the name, as in "Fremont, California", only reorders
        the matches so the named region comes first. It never invents a place and never removes the other candidates."""
        head, _, tail = query.partition(",")
        q, hint = _norm(head), _norm(tail.replace(",", " "))
        found = self._match(q, country_code, prefix)
        if not found and not hint and " " in q:
            # "fremont california" without a comma. Try the trailing word or two as the region.
            words = q.split()
            for cut in (1, 2):
                if len(words) > cut:
                    found = self._match(" ".join(words[:-cut]), country_code, prefix)
                    if found:
                        hint = " ".join(words[-cut:])
                        break
        if hint and found:
            def fits(p: Place) -> bool:
                names = {_norm(p.country_name), p.country_code.casefold(), p.admin1.casefold(), _norm(p.admin1_name)}
                names |= {"usa", "us", "united states of america", "america"} if p.country_code == "US" else set()
                names |= {"uk", "britain", "england"} if p.country_code == "GB" else set()
                return any(part and part in names for part in [hint] + hint.split())
            found = [p for p in found if fits(p)] + [p for p in found if not fits(p)]
        return found[:limit]

    def _match(self, q: str, country_code: Optional[str], prefix: bool) -> list[Place]:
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
                # Found under another spelling GeoNames records for this town. Show the spelling the reader used.
                shown = next((a for a in self._alt_names[place.source_id] if _norm(a) == q), place.name)
                if _norm(shown) in (_norm(place.admin1_name), _norm(place.country_name)):
                    shown = place.name                      # "New York" is also the state. Keep the city's own name
                alternate.append(replace(place, label=_label(shown, place)))
            elif prefix and len(q) >= 2 and name.startswith(q):
                starts.append(place)
        for group in (exact, alternate, starts):
            group.sort(key=lambda p: -p.population)
        return exact + alternate + starts


@lru_cache(maxsize=1)
def _tz_finder():
    from timezonefinder import TimezoneFinder

    return TimezoneFinder()


def timezone_at(latitude: float, longitude: float) -> Optional[str]:
    """IANA zone for coordinates, from zone boundary polygons. Offline."""
    if not (-90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0):
        raise ValueError("Latitude must be within 90 and longitude within 180 degrees")
    return _tz_finder().timezone_at(lat=latitude, lng=longitude)
