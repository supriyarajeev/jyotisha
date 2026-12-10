# Astronomical validation

Audit date 9 December 2026. Branch `audit-improvements`. Every number in this file was produced by running `python tools/validate_fixture.py` from the `backend` folder. No expected value was typed in by hand. The same comparison runs as tests `AST 001` to `AST 010` in `backend/tests/test_fixture_chennai.py`.

## 1. Fixture

| Item | Value |
|---|---|
| Date | 1 January 1990 |
| Local time | 12.00 noon |
| Place | Chennai, Tamil Nadu, India |
| Coordinates | 13.0827 N, 80.2707 E |
| Time zone | Asia/Kolkata, UTC+05.30 |
| Universal time | 1990-01-01 06:30:00 |
| Zodiac | Sidereal |
| Ayanamsha | Lahiri (Chitrapaksha) |
| Rahu and Ketu | Mean node |
| Houses | Whole sign from the Lagna |
| Positions | Apparent geocentric |
| Dasha year | 365.25 days |
| Swiss Ephemeris | Version 2.10.03, JPL based data files, Moshier fallback disabled |

## 2. What counts as independent

| Column | Source | Shares code with the application |
|---|---|---|
| App | The application's calculation record | It is the application |
| Independent | Julian Day by the Meeus algorithm. Sun, planets from PyMeeus (VSOP87). Moon from the Meeus lunar theory. Mean node from the Meeus polynomial. Ascendant from sidereal time and obliquity. Lahiri from its 1956 definition plus IAU 1976 precession. Rashi, Nakshatra, Pada and Dasha by arithmetic written in the validation script | No |
| PyJHora | PyJHora 5.0.6, an established Jyotisha library | Raw astronomy only. Both call the Swiss Ephemeris. Its ayanamsha handling, divisional charts and Dasha are separate code |

Jagannatha Hora itself is a Windows desktop program and could not be run in the audit environment. That comparison is recorded as Blocked. PyJHora is the established implementation used in its place.

## 3. Julian Day

| Quantity | Value |
|---|---|
| App, Julian Day (UT1) | 2447892.770837122 |
| Independent, Julian Day (UTC) | 2447892.770833333 |
| Difference | 0.327 seconds |
| Verdict | Expected. The application converts UTC to UT1, and UT1 minus UTC was about +0.33 s on this date |

## 4. Ayanamsha

| Quantity | App | Independent | Difference |
|---|---|---|---|
| Mean Lahiri | 023°43'02.70" | 023°43'02.67" | 0.030 arcsec |
| Applied Lahiri, with nutation | 023°43'14.54" | 023°43'14.51" | 0.036 arcsec |

## 5. Longitudes

Sidereal longitude, degrees. Difference is App minus the reference, in arcseconds. PyJHora uses the true node, so Rahu and Ketu are compared against the application run with the true node setting.

| Point | App | Independent | Difference | PyJHora | Difference |
|---|---|---|---|---|---|
| Lagna | 346°28'12.36" | 346°28'06.42" | 5.94 | 346°28'06.43" | 5.93 |
| Sun | 256°51'35.74" | 256°51'35.71" | 0.02 | 256°51'56.55" | 20.81 |
| Moon | 306°27'55.11" | 306°27'52.64" | 2.48 | 306°27'55.77" | 0.66 |
| Mars | 226°07'05.23" | 226°07'05.22" | 0.01 | 226°07'39.01" | 33.78 |
| Mercury | 272°00'51.97" | 272°00'51.95" | 0.02 | 272°00'47.86" | 4.10 |
| Jupiter | 071°27'32.11" | 071°27'32.26" | 0.15 | 071°27'20.19" | 11.92 |
| Venus | 282°31'48.02" | 282°31'48.01" | 0.02 | 282°31'46.80" | 1.22 |
| Saturn | 261°54'34.89" | 261°54'34.95" | 0.07 | 261°55'01.94" | 27.05 |
| Rahu | 294°43'35.09" | 294°43'35.08" | 0.00 | 293°08'34.67" | 6.14 |
| Ketu | 114°43'35.09" | 114°43'35.08" | 0.00 | 113°08'34.67" | 6.14 |

## 6. Rashi, Nakshatra, Pada, lord and motion

| Point | Rashi | Nakshatra | Pada | Nakshatra lord | Retrograde | Independent classification agrees | Independent motion agrees |
|---|---|---|---|---|---|---|---|
| Lagna | Meena | Uttara Bhadrapada | 4 | Saturn | n/a | Yes | n/a |
| Sun | Dhanu | Purva Ashadha | 2 | Venus | No | Yes | n/a |
| Moon | Kumbha | Dhanishta | 4 | Mars | No | Yes | n/a |
| Mars | Vrishchika | Anuradha | 4 | Saturn | No | Yes | Yes |
| Mercury | Makara | Uttara Ashadha | 2 | Sun | Yes | Yes | Yes |
| Jupiter | Mithuna | Ardra | 2 | Rahu | Yes | Yes | Yes |
| Venus | Makara | Shravana | 1 | Moon | Yes | Yes | Yes |
| Saturn | Dhanu | Purva Ashadha | 3 | Venus | No | Yes | Yes |
| Rahu | Makara | Dhanishta | 1 | Mars | Always, by definition | Yes | n/a |
| Ketu | Karka | Ashlesha | 3 | Mercury | Always, by definition | Yes | n/a |

Motion was checked independently by differencing the PyMeeus position one hour before and one hour after birth. The Sun and Moon never move backward, and the mean node always does, so those rows are not applicable.

## 7. Vimshottari Dasha

Birth Nakshatra Dhanishta, lord Mars. Balance of the Mars period at birth. App 0.10571 years. Independent 0.10607 years.

| Mahadasha | App start (UTC) | Independent start (UTC) | Difference |
|---|---|---|---|
| Mars | 1983-02-09 03:10:37 | 1983-02-09 06:20:38 | 3.17 hours |
| Rahu | 1990-02-08 21:10:37 | 1990-02-09 00:20:38 | 3.17 hours |
| Jupiter | 2008-02-09 09:10:37 | 2008-02-09 12:20:38 | 3.17 hours |
| Saturn | 2024-02-09 09:10:37 | 2024-02-09 12:20:38 | 3.17 hours |
| Mercury | 2043-02-09 03:10:37 | 2043-02-09 06:20:38 | 3.17 hours |
| Ketu | 2060-02-09 09:10:37 | 2060-02-09 12:20:38 | 3.17 hours |
| Venus | 2067-02-09 03:10:37 | 2067-02-09 06:20:38 | 3.17 hours |
| Sun | 2087-02-09 03:10:37 | 2087-02-09 06:20:38 | 3.17 hours |
| Moon | 2093-02-08 15:10:37 | 2093-02-08 18:20:38 | 3.17 hours |

Periods running on 2026-12-09 00:00:00 UTC.

| Level | App | Independent | App end (UTC) | Independent end (UTC) |
|---|---|---|---|---|
| Mahadasha | Saturn | Saturn | 2043-02-09 03:10:37 | 2043-02-09 06:20:38 |
| Antardasha | Saturn | Saturn | 2027-02-12 04:13:37 | 2027-02-12 07:23:38 |
| Pratyantardasha | Jupiter | Jupiter | 2027-02-12 04:13:37 | 2027-02-12 07:23:38 |

PyJHora, with both sides set to a mean sidereal year. All 81 Mahadasha and Antardasha pairs have the same lords (True). Worst start time difference 0.96 seconds.

## 8. Discrepancies and their causes

| ID | Observation | Size | Cause | Expected from conventions |
|---|---|---|---|---|
| V 01 | First run of the independent Lahiri value was larger than the application's for every point | 16.74 arcsec | The audit script first treated the defining value, 23°15'00.658" on 21 March 1956, as a mean value. The Indian Astronomical Ephemeris defines it as the true value, which includes nutation. Nutation at that instant was 16.77 arcsec. The script was corrected. The application was not changed | Yes. An error in the reference, found and fixed |
| V 02 | Moon differs from the independent value | 2.48 arcsec | The Meeus lunar theory is accurate to about 10 arcsec. The application uses the full JPL based ephemeris | Yes |
| V 03 | Lagna differs from the independent value | 5.94 arcsec | The independent ascendant uses UTC. The application uses UT1, 0.33 s later, and the Lagna moves about 15 arcsec per second of time | Yes |
| V 04 | Dasha start dates differ from the independent dates | 3.17 hours | Follows from V 02. One arcsecond of Moon longitude moves a 7 year Mars period by about 1.3 hours | Yes |
| V 05 | PyJHora longitudes differ | up to 33.78 arcsec (Mars) | PyJHora reports true positions. The application reports apparent positions, which include light time and aberration | Yes. Documented in CALCULATION_CONVENTIONS.md |
| V 06 | Julian Day differs | 0.327 s | UT1 against UTC | Yes |

No discrepancy remains unexplained. No application value was changed as a result of this validation.

## 9. Wider evidence already in the test suite

| Check | Size | Result |
|---|---|---|
| Sun, Moon and five planets against PyMeeus on 8 dates from 1925 to 2040 | 56 comparisons | Pass |
| Sun at 3 published equinox and solstice instants, Moon at 3 published new and full moons | 6 | Pass |
| Ascendant against first principles, 6 dates by 6 places from 34 S to 64 N | 36 | Pass |
| Longitudes and Lagna against PyJHora on random charts | 60 charts in the suite, 1000 in `tools/verify_reference.py` | Pass, worst 60.6 arcsec |
| 13 divisional charts against PyJHora | 9600 placements in the suite, 120000 in the tool | 0 mismatches |
| Dasha lords and dates against PyJHora under the same year length | 4860 periods | 0 wrong lords, all within 2 minutes |

## 10. Limits of this validation

1. One fixed chart is examined in full detail here. Breadth comes from the random chart comparisons in section 9.
2. PyJHora and the application share the Swiss Ephemeris for raw positions. The fully independent check of raw positions is the PyMeeus column.
3. Jagannatha Hora was not run. Status Blocked.
4. Delta T for the fixture is taken from the Swiss Ephemeris in both columns. It is an observed quantity and has no independent formula at this precision.
5. This validates astronomy and arithmetic. It says nothing about whether astrological interpretation is true.

## Version 0.7.0 addendum

A reported difference in Venus between an older PDF and the current output was examined. The current engine gives the same sidereal sign under all four of its settings, and the older figure equals the tropical position. Details are in `PDF_QA_REPORT.md` section 1. No astronomical code changed in 0.7.0. Dasha dates are stated in UTC with a year of 365.25 days, and every period begins at the instant the previous one ends, which `verify_export` now checks before any report is printed.

## Addendum, version 0.9.2. NASA JPL Horizons

Tropical apparent longitudes of the Sun, Moon and five planets were compared with NASA JPL Horizons (DE441) at three instants. Largest difference 0.088 arcsecond. The table, the settings and the limits are in section 7 of `REFERENCE_USAGE_AUDIT.md`. The values are held in `backend/tests/test_sources.py` and checked on every run.
