"""Build the compact place list the application loads at run time.

    PYTHONPATH=. python tools/build_places.py

Reads the GeoNames cities packaged with geonamescache (cities with a population above 15,000) and the region names in
jyotisha/data_admin1.json, and writes jyotisha/data_places.tsv.gz. One city per line. The application then needs neither
geonamescache nor a large dictionary in memory. Run this again when geonamescache is updated. GeoNames data is CC BY 4.0.
"""
import gzip
import json
from pathlib import Path

import geonamescache

from jyotisha.geocoding import _norm

SEP = "\x1f"
ROOT = Path(__file__).resolve().parent.parent / "jyotisha"


def clean(text: str) -> str:
    return " ".join(str(text).replace(SEP, " ").split())


def main() -> None:
    gc = geonamescache.GeonamesCache()
    countries = {code: c["name"].strip() for code, c in gc.get_countries().items()}
    regions = {tuple(k.split(".", 1)): v for k, v in json.loads((ROOT / "data_admin1.json").read_text(encoding="utf-8")).items()}
    regions.update({("US", code): st["name"] for code, st in gc.get_us_states().items()})
    lines = []
    for gid, c in gc.get_cities().items():
        raw, norm, seen = [], [], set()
        for a in c.get("alternatenames", ()):
            a = clean(a)
            n = _norm(a)
            if a and n and n not in seen:              # one entry for each distinct spelling once accents and case are set aside
                seen.add(n); raw.append(a); norm.append(n)
        cc, admin1 = c["countrycode"], c.get("admin1code", "")
        lines.append("\t".join([str(gid), clean(c["name"]), cc, admin1, repr(float(c["latitude"])), repr(float(c["longitude"])), c["timezone"],
                                str(int(c.get("population", 0))), clean(countries.get(cc, cc)), clean(regions.get((cc, admin1), "")), SEP.join(raw), SEP.join(norm)]))
    out = ROOT / "data_places.tsv.gz"
    with gzip.GzipFile(out, "wb", compresslevel=9, mtime=0) as f:      # mtime 0, so the same data always gives the same file
        f.write(("\n".join(lines) + "\n").encode("utf-8"))
    from importlib.metadata import version
    (ROOT / "data_places.json").write_text(json.dumps({"source": "GeoNames, cities with a population above 15,000, as packaged by geonamescache",
                                                       "geonamescache": version("geonamescache"), "cities": len(lines)}, indent=1) + "\n", encoding="utf-8")
    print(f"{len(lines)} cities, {out.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
