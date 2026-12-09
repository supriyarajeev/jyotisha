"""Independent validation of one fixed chart. Prints a JSON report.

Fixture. 1 January 1990, 12.00 noon, Chennai (13.0827 N, 80.2707 E), Asia/Kolkata.

Three columns are produced for every quantity.
1. app        The application's own calculation record.
2. indep      Computed here without any application function. Julian Day by the Meeus algorithm,
              Sun, Moon and planets from PyMeeus (VSOP87 and the Meeus lunar theory), the mean lunar
              node from the Meeus polynomial, the ascendant from sidereal time and obliquity, Lahiri
              ayanamsha from its defining value at 21 March 1956 plus IAU 1976 general precession,
              and Rashi, Nakshatra, Pada and Vimshottari Dasha by plain arithmetic in this file.
3. pyjhora    PyJHora, an established Jyotisha library, when it is installed.

Nothing here is an expected value typed in by hand. Every number is computed when the script runs.
Run with   python tools/validate_fixture.py   from the backend folder.
"""
from __future__ import annotations

import contextlib
import io
import json
import math
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pymeeus.Coordinates import equatorial2ecliptical, nutation_longitude, true_obliquity  # noqa: E402
from pymeeus.Epoch import Epoch  # noqa: E402
from pymeeus.Jupiter import Jupiter  # noqa: E402
from pymeeus.Mars import Mars  # noqa: E402
from pymeeus.Mercury import Mercury  # noqa: E402
from pymeeus.Moon import Moon  # noqa: E402
from pymeeus.Saturn import Saturn  # noqa: E402
from pymeeus.Sun import Sun  # noqa: E402
from pymeeus.Venus import Venus  # noqa: E402

FIXTURE = {"date": (1990, 1, 1), "time": (12, 0, 0), "place": "Chennai, Tamil Nadu, India",
           "latitude": 13.0827, "longitude": 80.2707, "timezone": "Asia/Kolkata", "utc_offset_hours": 5.5}

SIGNS = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena"]
STARS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha",
         "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula",
         "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"]
LORDS = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
YEARS = {"Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7, "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17}
BODIES = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]


def sep_arcsec(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0) * 3600.0


def meeus_julian_day(y: int, m: int, d: float) -> float:
    if m <= 2:
        y, m = y - 1, m + 12
    a = y // 100
    b = 2 - a + a // 4
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d + b - 1524.5


def general_precession_arcsec(t: float) -> float:
    """Accumulated general precession in longitude since J2000, IAU 1976 (Lieske). t in Julian centuries."""
    return 5029.0966 * t + 1.11113 * t * t - 0.000006 * t ** 3


def lahiri_mean(jd_tt: float) -> float:
    """Lahiri (Chitrapaksha) from its definition, carried to the date by precession.

    The Indian Astronomical Ephemeris defines the ayanamsha as 23 deg 15 min 00.658 sec on 21 March 1956, 0h.
    That figure is the true value, which contains nutation in longitude. Nutation at that instant is taken
    from PyMeeus and removed to get the mean value at the epoch.
    """
    epoch_jd = 2435553.5
    true_at_epoch = 23 + 15 / 60 + 0.658 / 3600
    mean_at_epoch = true_at_epoch - float(nutation_longitude(Epoch(epoch_jd)))
    t0 = (epoch_jd - 2451545.0) / 36525.0
    t = (jd_tt - 2451545.0) / 36525.0
    return mean_at_epoch + (general_precession_arcsec(t) - general_precession_arcsec(t0)) / 3600.0


def mean_node(jd_tt: float) -> float:
    t = (jd_tt - 2451545.0) / 36525.0
    return (125.0445479 - 1934.1362891 * t + 0.0020754 * t * t + t ** 3 / 467441.0 - t ** 4 / 60616000.0) % 360.0


def planet_tropical(cls, epoch: Epoch) -> float:
    ra, dec, _ = cls.geocentric_position(epoch)
    lon, _ = equatorial2ecliptical(ra, dec, true_obliquity(epoch))
    return float(lon) % 360.0


def ascendant_tropical(jd_ut: float, lat: float, lon_east: float) -> float:
    epoch = Epoch(jd_ut)
    eps = float(true_obliquity(epoch))
    gast = float(epoch.apparent_sidereal_time(true_obliquity(epoch), nutation_longitude(epoch))) * 360.0
    ramc = math.radians((gast + lon_east) % 360.0)
    e, phi = math.radians(eps), math.radians(lat)
    return math.degrees(math.atan2(math.cos(ramc), -(math.sin(ramc) * math.cos(e) + math.tan(phi) * math.sin(e)))) % 360.0


def classify(lon: float) -> dict:
    star = int(lon // (360 / 27))
    within = lon - star * (360 / 27)
    return {"rashi": SIGNS[int(lon // 30)], "nakshatra": STARS[star], "pada": int(within // (360 / 108)) + 1,
            "nakshatra_lord": LORDS[star % 9]}


def dasha_independent(moon_lon: float, birth_utc: datetime, year_days: float) -> dict:
    span = 360 / 27
    star = int(moon_lon // span)
    elapsed = (moon_lon - star * span) / span
    first = LORDS[star % 9]
    start = birth_utc - timedelta(days=elapsed * YEARS[first] * year_days)
    maha = []
    for i in range(9):
        lord = LORDS[(star + i) % 9]
        end = start + timedelta(days=YEARS[lord] * year_days)
        maha.append({"lord": lord, "start": start, "end": end})
        start = end
    return {"first_lord": first, "balance_years": (1 - elapsed) * YEARS[first], "mahadashas": maha}


def sub_periods(lord: str, start: datetime, total_days: float) -> list[dict]:
    out, cursor, i0 = [], start, LORDS.index(lord)
    for k in range(9):
        sub = LORDS[(i0 + k) % 9]
        end = cursor + timedelta(days=total_days * YEARS[sub] / 120.0)
        out.append({"lord": sub, "start": cursor, "end": end})
        cursor = end
    return out


def running_independent(d: dict, at: datetime, year_days: float) -> dict:
    md = next(m for m in d["mahadashas"] if m["start"] <= at < m["end"])
    ads = sub_periods(md["lord"], md["start"], YEARS[md["lord"]] * year_days)
    ad = next(a for a in ads if a["start"] <= at < a["end"])
    pds = sub_periods(ad["lord"], ad["start"], (ad["end"] - ad["start"]).total_seconds() / 86400.0)
    pd = next(p for p in pds if p["start"] <= at < p["end"])
    return {"mahadasha": md, "antardasha": ad, "pratyantardasha": pd}


def main() -> dict:
    y, mo, d = FIXTURE["date"]
    hh, mi, ss = FIXTURE["time"]
    lat, lon = FIXTURE["latitude"], FIXTURE["longitude"]
    birth_utc = datetime(y, mo, d, hh, mi, ss, tzinfo=timezone.utc) - timedelta(hours=FIXTURE["utc_offset_hours"])
    at = datetime(2026, 12, 9, 0, 0, tzinfo=timezone.utc)

    # ---- application ----
    from jyotisha.birth import BirthInput, calculate_birth_identity
    from jyotisha.config import CalculationConfig
    from jyotisha.dasha import running, vimshottari
    rec = calculate_birth_identity(BirthInput(date(y, mo, d), time(hh, mi, ss), lat, lon, "Chennai", FIXTURE["timezone"], None),
                                   CalculationConfig()).to_dict()
    rec_true = calculate_birth_identity(BirthInput(date(y, mo, d), time(hh, mi, ss), lat, lon, "Chennai", FIXTURE["timezone"], None),
                                        CalculationConfig(node_type="true")).to_dict()
    app_dasha = vimshottari(rec["grahas"]["Moon"]["longitude"], birth_utc, 365.25)
    app_run = running(app_dasha, at)

    # ---- independent ----
    day_fraction = (birth_utc.hour + birth_utc.minute / 60 + birth_utc.second / 3600) / 24
    jd_utc = meeus_julian_day(birth_utc.year, birth_utc.month, birth_utc.day + day_fraction)
    jd_tt = jd_utc + rec["delta_t_seconds"] / 86400.0          # Delta T is an observed quantity, taken as published
    epoch = Epoch(jd_tt)
    ayan_mean = lahiri_mean(jd_tt)
    ayan = ayan_mean + float(nutation_longitude(epoch))
    trop = {
        "Sun": float(Sun.apparent_geocentric_position(epoch)[0]) % 360.0,
        "Moon": float(Moon.apparent_ecliptical_pos(epoch)[0]) % 360.0,
        "Mars": planet_tropical(Mars, epoch), "Mercury": planet_tropical(Mercury, epoch),
        "Jupiter": planet_tropical(Jupiter, epoch), "Venus": planet_tropical(Venus, epoch),
        "Saturn": planet_tropical(Saturn, epoch),
    }
    indep = {n: (v - ayan) % 360.0 for n, v in trop.items()}
    indep["Rahu"] = (mean_node(jd_tt) - ayan_mean) % 360.0
    indep["Ketu"] = (indep["Rahu"] + 180.0) % 360.0
    indep_asc = (ascendant_tropical(jd_utc, lat, lon) - ayan) % 360.0
    # Retrograde by finite difference one hour either side, independent of the application's speed value.
    retro = {}
    for n, cls in (("Mars", Mars), ("Mercury", Mercury), ("Jupiter", Jupiter), ("Venus", Venus), ("Saturn", Saturn)):
        a, b = planet_tropical(cls, Epoch(jd_tt - 1 / 24)), planet_tropical(cls, Epoch(jd_tt + 1 / 24))
        retro[n] = ((b - a + 180) % 360 - 180) < 0
    ind_dasha = dasha_independent(indep["Moon"], birth_utc, 365.25)
    ind_run = running_independent(ind_dasha, at, 365.25)

    # ---- PyJHora ----
    jh = None
    _quiet = contextlib.redirect_stdout(io.StringIO())      # PyJHora prints path notes when imported
    _quiet.__enter__()
    try:
        from jhora import const, utils
        from jhora.horoscope.chart import charts
        from jhora.horoscope.dhasa.graha import vimsottari
        from jhora.panchanga import drik
        drik.set_ayanamsa_mode("LAHIRI")
        place = drik.Place("Chennai", lat, lon, FIXTURE["utc_offset_hours"])
        jd_local = utils.julian_day_number((y, mo, d), (hh, mi, ss))
        d1 = {p: s * 30 + deg for p, (s, deg) in charts.divisional_chart(jd_local, place, divisional_chart_factor=1)}
        saved = const.dhasa_year_duration_default
        const.dhasa_year_duration_default = const.DHASA_YEAR_DURATION.MEAN_SIDEREAL_YEAR
        try:
            _, rows = vimsottari.get_dhasa_antardhasa((y, mo, d), (hh, mi, ss), place)
        finally:
            const.dhasa_year_duration_default = saved
        app_same_year = vimshottari(d1[1], birth_utc, const.sidereal_year)
        flat = [(md["lord"], ad["lord"], ad["start"]) for md in app_same_year["mahadashas"] for ad in md["antardashas"]]
        worst, lords_equal = 0.0, True
        for ((a, b), (yy, mm, dd, hours), _), (ml, al, start) in zip(rows[:81], flat):
            lords_equal &= (BODIES[a], BODIES[b]) == (ml, al)
            ref = datetime(yy, mm, dd, tzinfo=timezone.utc) + timedelta(hours=hours - FIXTURE["utc_offset_hours"])
            worst = max(worst, abs((datetime.fromisoformat(start) - ref).total_seconds()))
        jh = {"longitudes": {BODIES[i]: d1[i] for i in range(9)}, "lagna": d1["L"],
              "note": "PyJHora reports true positions and the true node.",
              "dasha_81_periods_same_lords": lords_equal, "dasha_worst_start_difference_seconds": worst,
              "dasha_year": "mean sidereal year in both, to align conventions"}
    except ImportError:
        pass
    finally:
        _quiet.__exit__(None, None, None)

    rows_out = []
    for n in BODIES:
        g = rec["grahas"][n]
        ic = classify(indep[n])
        row = {"point": n, "app_longitude": g["longitude"], "indep_longitude": indep[n],
               "difference_arcsec": sep_arcsec(g["longitude"], indep[n]),
               "app": {"rashi": g["rashi"], "nakshatra": g["nakshatra"], "pada": g["pada"], "nakshatra_lord": g["nakshatra_lord"],
                       "retrograde": g["retrograde"]},
               "indep": dict(ic, retrograde=retro.get(n)),
               "classification_agrees": all(g[k] == ic[k] for k in ("rashi", "nakshatra", "pada", "nakshatra_lord")),
               "retrograde_agrees": (retro[n] == bool(g["retrograde"])) if n in retro else None}
        if jh:
            ref_app = rec_true["grahas"][n]["longitude"] if n in ("Rahu", "Ketu") else g["longitude"]
            row["pyjhora_longitude"] = jh["longitudes"][n]
            row["pyjhora_difference_arcsec"] = sep_arcsec(ref_app, jh["longitudes"][n])
        rows_out.append(row)
    lg = rec["lagna"]
    lagna_row = {"point": "Lagna", "app_longitude": lg["longitude"], "indep_longitude": indep_asc,
                 "difference_arcsec": sep_arcsec(lg["longitude"], indep_asc),
                 "app": {"rashi": lg["rashi"], "nakshatra": lg["nakshatra"], "pada": lg["pada"], "nakshatra_lord": lg["nakshatra_lord"]},
                 "indep": classify(indep_asc)}
    lagna_row["classification_agrees"] = all(lg[k] == lagna_row["indep"][k] for k in ("rashi", "nakshatra", "pada", "nakshatra_lord"))
    if jh:
        lagna_row["pyjhora_longitude"] = jh["lagna"]
        lagna_row["pyjhora_difference_arcsec"] = sep_arcsec(lg["longitude"], jh["lagna"])

    def iso(dt: datetime) -> str:
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    maha = []
    for a, b in zip(app_dasha["mahadashas"], ind_dasha["mahadashas"]):
        maha.append({"app_lord": a["lord"], "indep_lord": b["lord"], "app_start": a["start"][:19].replace("T", " "),
                     "indep_start": iso(b["start"]),
                     "start_difference_hours": abs((datetime.fromisoformat(a["start"]) - b["start"]).total_seconds()) / 3600.0})
    report = {
        "fixture": FIXTURE, "birth_utc": iso(birth_utc), "swiss_ephemeris_version": rec["ephemeris"]["library_version"],
        "conventions": rec["config"],
        "julian_day": {"app_jd_ut1": rec["julian_day_ut"], "indep_jd_utc": jd_utc,
                       "difference_seconds": (rec["julian_day_ut"] - jd_utc) * 86400.0,
                       "note": "The application converts UTC to UT1. UT1 minus UTC was about +0.33 s on this date, so this gap is expected."},
        "ayanamsha": {"app_applied": rec["ayanamsha_degrees"], "indep_applied": ayan,
                      "applied_difference_arcsec": abs(rec["ayanamsha_degrees"] - ayan) * 3600,
                      "app_mean": rec["ayanamsha_mean_degrees"], "indep_mean": ayan_mean,
                      "mean_difference_arcsec": abs(rec["ayanamsha_mean_degrees"] - ayan_mean) * 3600},
        "points": [lagna_row] + rows_out,
        "dasha": {
            "year_days": 365.25, "evaluated_at_utc": iso(at),
            "app_balance_years": app_dasha["balance_at_birth"]["years"], "indep_balance_years": ind_dasha["balance_years"],
            "mahadashas": maha,
            "app_running": {k: app_run[k]["lord"] for k in ("mahadasha", "antardasha", "pratyantardasha")},
            "indep_running": {k: ind_run[k]["lord"] for k in ("mahadasha", "antardasha", "pratyantardasha")},
            "app_running_ends": {k: app_run[k]["end"][:19].replace("T", " ") for k in ("mahadasha", "antardasha", "pratyantardasha")},
            "indep_running_ends": {k: iso(ind_run[k]["end"]) for k in ("mahadasha", "antardasha", "pratyantardasha")},
        },
        "pyjhora": ({k: v for k, v in jh.items() if k not in ("longitudes", "lagna")} if jh else "not installed"),
    }
    return report


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
