"""Command line birth identity.

Example
    python -m jyotisha.cli --date 1990-01-15 --time 06:30 --place Bengaluru --country IN
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, time

from .birth import BirthInput, calculate_birth_identity
from .config import CalculationConfig
from .geocoding import OfflineGazetteer
from .timeres import AmbiguousLocalTime, TimeResolutionError


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Deterministic birth identity (Rashi, Nakshatra, Pada, Lagna)")
    p.add_argument("--date", required=True, help="YYYY-MM-DD")
    p.add_argument("--time", required=True, help="HH:MM or HH:MM:SS, local civil time at the birthplace")
    p.add_argument("--place", help="City name, resolved offline")
    p.add_argument("--country", help="Two letter country code to narrow the place search")
    p.add_argument("--pick", type=int, default=None, help="Candidate number when several places match")
    p.add_argument("--lat", type=float)
    p.add_argument("--lon", type=float)
    p.add_argument("--tz", help="IANA zone, derived from coordinates when omitted")
    p.add_argument("--fold", type=int, choices=(0, 1))
    p.add_argument("--ayanamsha", default="lahiri")
    p.add_argument("--node", default="mean")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)

    place_name = a.place or ""
    if a.lat is not None and a.lon is not None:
        lat, lon = a.lat, a.lon
    elif a.place:
        found = OfflineGazetteer().search(a.place, a.country)
        if not found:
            print(f"No place named {a.place!r} was found. Supply --lat and --lon.", file=sys.stderr)
            return 2
        if len(found) > 1 and a.pick is None:
            print("Several places match. Run again with --pick N.", file=sys.stderr)
            for i, c in enumerate(found, 1):
                print(f"  {i}. {c.name}, {c.admin1}, {c.country_code}  "
                      f"lat {c.latitude} lon {c.longitude}  {c.timezone_id}", file=sys.stderr)
            return 2
        chosen = found[(a.pick or 1) - 1]
        lat, lon = chosen.latitude, chosen.longitude
        place_name = f"{chosen.name}, {chosen.admin1}, {chosen.country_code}"
    else:
        print("Supply --place or both --lat and --lon.", file=sys.stderr)
        return 2

    try:
        rec = calculate_birth_identity(
            BirthInput(date.fromisoformat(a.date), time.fromisoformat(a.time), lat, lon,
                       place_name, a.tz, a.fold),
            CalculationConfig(ayanamsha=a.ayanamsha, node_type=a.node),
        )
    except AmbiguousLocalTime as exc:
        print(str(exc), file=sys.stderr)
        for o in exc.options:
            print(f"  --fold {o['fold']}  UTC{o['utc_offset']}  {o['description']}", file=sys.stderr)
        return 3
    except (TimeResolutionError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 3

    if a.json:
        print(json.dumps(rec.to_dict(), indent=2, default=str))
        return 0

    b, rt = rec.birth_identity, rec.resolved_time
    print(f"Birthplace      {place_name}  (lat {lat}, lon {lon})")
    print(f"Local time      {rt['local']}  {rt['timezone_id']}  UTC{rt['utc_offset']} {rt['zone_abbreviation']}")
    print(f"UTC             {rt['utc']}")
    print(f"Julian Day UT   {rec.julian_day_ut:.6f}")
    print(f"Ayanamsha       {rec.config['ayanamsha']}  {rec.ayanamsha_dms} applied  ({rec.ayanamsha_mean_dms} mean, without nutation)")
    print(f"Nodes           {rec.config['node_type']}    Houses {rec.config['house_system']}")
    print()
    print(f"Janma Rashi     {b['janma_rashi']} ({b['janma_rashi_english']})")
    print(f"Janma Nakshatra {b['janma_nakshatra']}  Pada {b['nakshatra_pada']}  Lord {b['nakshatra_lord']}")
    print(f"Lagna           {b['lagna']} ({b['lagna_english']})  {b['lagna_degrees']}")
    print()
    print(f"{'Point':<9}{'Longitude':<15}{'Rashi':<12}{'In sign':<15}{'Nakshatra':<18}{'Pada':<5}{'House':<6}Retro")
    for pt in [rec.lagna, *rec.grahas.values()]:
        retro = "" if pt.retrograde is None else ("R" if pt.retrograde else "")
        print(f"{pt.name:<9}{pt.longitude_dms:<15}{pt.rashi:<12}{pt.degrees_in_rashi_dms:<15}"
              f"{pt.nakshatra:<18}{pt.pada:<5}{pt.house:<6}{retro}")
    if rec.warnings:
        print()
        for w in rec.warnings:
            print(f"WARNING  {w}")
    print()
    print(f"Fingerprint     {rec.fingerprint}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
