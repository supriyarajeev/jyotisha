# Calculation Conventions

Governing document. Code in `backend/jyotisha` must match this file. A change to any default below needs a change here in the same commit, a version bump, and a note in the changelog section at the bottom.

## 1. Baseline

| Item | Convention | Configurable | Where enforced |
|---|---|---|---|
| Tradition | South Indian Parashari | No | `config.py` |
| Zodiac | Sidereal | No | `config.py` |
| Ayanamsha | Lahiri (Chitrapaksha) | Yes. Krishnamurti and Raman available | `config.py`, `ephemeris/swiss.py` |
| Planetary theory | Drik Ganita (observed positions). Vakya is not supported | No | `ephemeris/swiss.py` |
| Position type | Apparent geocentric ecliptic longitude of date | No | `ephemeris/swiss.py` |
| Rahu and Ketu | Mean node. True node available | Yes | `config.py` |
| Ketu | Rahu plus exactly 180 degrees | No | `ephemeris/swiss.py` |
| Houses | Whole sign from the Lagna sign | No (Bhava calculations arrive later as a separate view) | `zodiac.py` |
| Nakshatra system | 27 Nakshatras of 13 degrees 20 minutes, 4 Padas of 3 degrees 20 minutes | No | `zodiac.py` |
| Dasha year | 365.25 days. Recorded now, used from Phase 4 | Yes, from Phase 4 | `config.py` |
| Calendar | Gregorian for all dates | No | `ephemeris/swiss.py` |

Schools are never mixed silently. Jaimini and KP methods are out of scope until added as separate modules.

## 2. Time

1. Birth time is local civil time at the birthplace.
2. The UTC offset comes from the IANA time zone database for the birth date. The present day offset is never assumed.
3. The zone is found from coordinates through zone boundary polygons (`timezonefinder`). A user supplied zone overrides it and a mismatch produces a warning.
4. A local time inside a daylight saving gap is rejected. A local time inside a repeated hour is rejected until the user picks the first or second occurrence.
5. Julian Day in UT and in Terrestrial Time both come from the Swiss Ephemeris `utc_to_jd` routine, which applies leap seconds and Delta T.
6. Before 1970 the IANA database is reliable only for the reference city of each zone. Every such chart carries a warning. Example. `Asia/Kolkata` in 1900 returns a +05:21:10 offset, which is Madras time and is wrong for a Bombay birth.

## 3. Ayanamsha detail

Swiss Ephemeris applies the ayanamsha including nutation in longitude. The record stores both values.

| Field | Meaning | Value at 2000 Jan 1, 00h UT |
|---|---|---|
| `ayanamsha_degrees` | Value applied to positions, nutation included | 23 deg 51 min 11.53 sec |
| `ayanamsha_mean_degrees` | Mean value, nutation removed | 23 deg 51 min 25.46 sec |

The two differ by up to about 17 arcseconds. When comparing against other software, first find out which of the two that software displays.

## 4. Precision rules

1. No longitude is rounded before its sign, Nakshatra or Pada is decided. Classification uses exact rational arithmetic.
2. Degree, minute and second strings are for display only.
3. The engine requires the Swiss Ephemeris data files (JPL based). If they are missing it raises an error. It never falls back to the lower precision Moshier model unless a developer sets `allow_moshier`.
4. A boundary exactly at k times 13 degrees 20 minutes belongs to the Nakshatra that starts there.

## 5. Reproducibility

Every `CalculationRecord` stores birth input, coordinates, zone id, UTC timestamp, both Julian Days, Delta T, ephemeris engine and version, data model used, both ayanamsha values, node type, house system, Dasha year length, software version and calculation timestamp.

The fingerprint is the SHA-256 of birth input (without the place label), configuration, ephemeris engine, library version, model used and software version. Identical fingerprints mean identical charts.

## 6. Warnings the engine must raise

| Condition | Threshold |
|---|---|
| Lagna near a sign boundary | under 1 degree |
| Moon near a Nakshatra boundary | under 0.25 degree |
| Moon near a sign boundary | under 0.25 degree |
| Birth before 1970 | always |
| Date in the local mean time era | always |
| Birth time on a round 5 minute mark | always |

## 7. Not yet implemented

Combustion, dignity, Moolatrikona, aspects, conjunction orbs, divisional charts, Bhava (unequal house) charts, Dasha, transits. Each needs its convention written here before any code is merged.

## 8. Changelog

| Version | Change |
|---|---|
| 0.1.0 | Initial conventions for Phase 2 |
