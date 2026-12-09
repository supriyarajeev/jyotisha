"""Large reference run against PyJHora. Usage  python tools/verify_reference.py 500

Prints how many charts, longitudes, divisional placements and Dasha periods were compared and the worst difference.
"""
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from jhora import const, utils  # noqa: E402
from jhora.horoscope.chart import charts  # noqa: E402
from jhora.horoscope.dhasa.graha import vimsottari  # noqa: E402
from jhora.panchanga import drik  # noqa: E402

from jyotisha.config import CalculationConfig  # noqa: E402
from jyotisha.dasha import vimshottari  # noqa: E402
from jyotisha.ephemeris import SwissEphemerisEngine  # noqa: E402
from jyotisha.vargas import VARGAS, varga_sign  # noqa: E402
from jyotisha.zodiac import nakshatra_of, rashi_of  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
NAMES = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
engine, cfg = SwissEphemerisEngine(), CalculationConfig(node_type="true")
const.dhasa_year_duration_default = const.DHASA_YEAR_DURATION.MEAN_TROPICAL_YEAR
rng = random.Random(2026)
sep = lambda a, b: abs((a - b + 180) % 360 - 180)  # noqa: E731
worst_lon = worst_dasha = 0.0
n_lon = n_varga = n_dasha = sign_same = sign_total = nak_same = bad_varga = bad_dasha = slow_dasha = 0
for i in range(N):
    dob = (rng.randint(1920, 2030), rng.randint(1, 12), rng.randint(1, 28))
    tob = (rng.randint(0, 23), rng.randint(0, 59), rng.randint(0, 59))
    lat, lon = rng.uniform(-50, 62), rng.uniform(-150, 150)
    tz = float(round(lon / 15))
    drik.set_ayanamsa_mode("LAHIRI")
    place = drik.Place("x", lat, lon, tz)
    jd = utils.julian_day_number(dob, tob)
    ref = {p: s * 30 + d for p, (s, d) in charts.divisional_chart(jd, place, divisional_chart_factor=1)}
    utc = datetime(*dob, *tob, tzinfo=timezone.utc) - timedelta(hours=tz)
    j = engine.julian_day(utc)
    mine = {k: v.longitude for k, v in engine.positions(j.jd_ut, cfg).items()}
    mine_l = dict(enumerate(mine[n] for n in NAMES))
    mine_l["L"] = engine.ascendant(j.jd_ut, lat, lon, cfg)[0]
    for k, v in ref.items():
        d = sep(mine_l[k], v)
        worst_lon = max(worst_lon, d)
        n_lon += 1
        sign_total += 1
        sign_same += rashi_of(mine_l[k]).index == rashi_of(v).index
        nak_same += nakshatra_of(mine_l[k]).index == nakshatra_of(v).index
    for n in VARGAS:
        if n == 1:
            continue
        for p, (s, _) in charts.divisional_chart(jd, place, divisional_chart_factor=n, **({"chart_method": 2} if n == 2 else {})):
            n_varga += 1
            bad_varga += varga_sign(ref[p], n) != s
    if i % 5 == 0:
        _, rows = vimsottari.get_dhasa_antardhasa(dob, tob, place)
        m = vimshottari(ref[1], utc, const.tropical_year)
        flat = [(md["lord"], ad["lord"], ad["start"]) for md in m["mahadashas"] for ad in md["antardashas"]]
        for ((a, b), (y, mo, dd, h), _), (ml, al, st) in zip(rows[:81], flat):
            n_dasha += 1
            diff = abs((datetime.fromisoformat(st) - (datetime(y, mo, dd, tzinfo=timezone.utc) + timedelta(hours=h - tz))).total_seconds())
            worst_dasha = max(worst_dasha, diff)
            bad_dasha += (NAMES[a], NAMES[b]) != (ml, al)
            slow_dasha += diff > 120
print(f"charts {N}")
print(f"longitudes compared {n_lon}, worst difference {worst_lon * 3600:.1f} arcseconds")
print(f"same sign {sign_same} of {sign_total}, same nakshatra {nak_same} of {sign_total}")
print(f"divisional placements compared {n_varga}, mismatches {bad_varga}")
print(f"dasha periods compared {n_dasha}, wrong lord {bad_dasha}, more than 2 minutes apart {slow_dasha}, worst date difference {worst_dasha / 60:.0f} minutes")
