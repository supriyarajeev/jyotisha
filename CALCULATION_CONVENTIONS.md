# Calculation Conventions

Governing document. Code in `backend/jyotisha` must match this file. A change to any default below needs a change here in the same commit, a version bump, and a note in the changelog section at the bottom.

## 1. Baseline

| Item | Convention | Configurable | Where enforced |
|---|---|---|---|
| Tradition | Parashari. Charts are drawn in the fixed sign layout | No | `config.py` |
| Zodiac | Sidereal | No | `config.py` |
| Ayanamsha | Lahiri (Chitrapaksha) | Yes. Krishnamurti and Raman available | `config.py`, `ephemeris/swiss.py` |
| Planetary theory | Drik Ganita (observed positions). Vakya is not supported | No | `ephemeris/swiss.py` |
| Position type | Apparent geocentric ecliptic longitude of date | No | `ephemeris/swiss.py` |
| Rahu and Ketu | Mean node. True node available | Yes | `config.py` |
| Ketu | Rahu plus exactly 180 degrees | No | `ephemeris/swiss.py` |
| Houses | Whole sign from the Lagna sign | No (a Bhava chart would be a separate view) | `zodiac.py` |
| Nakshatra system | 27 Nakshatras of 13 degrees 20 minutes, 4 Padas of 3 degrees 20 minutes | No | `zodiac.py` |
| Dasha year | Mean year of 365.25 days | In code. Not yet in the interface | `config.py`, `dasha.py` |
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

Bhava (unequal house) charts, Shadbala and other numeric strengths, Ashtakavarga, temporary and compound planetary relationships, Jaimini methods, Dasha systems other than Vimshottari. Each needs its convention written here before any code is merged.

## 8. Divisional charts

13 charts are supported. D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D30, D60. Each has its own explicit rule in `vargas.py` and the rule text is shown to the user beside the chart.

| Chart | Rule |
|---|---|
| D2 Hora | Parashara Hora. Odd signs give the Sun's Hora then the Moon's. Even signs reverse. Only Simha and Karka occur |
| D3 Drekkana | Sign itself, 5th, 9th |
| D4 Chaturthamsa | Sign itself, 4th, 7th, 10th |
| D7 Saptamsa | From the sign itself in odd signs, from the 7th in even signs |
| D9 Navamsa | From the sign itself in movable signs, the 9th in fixed, the 5th in dual |
| D10 Dasamsa | From the sign itself in odd signs, from the 9th in even signs |
| D12 Dwadasamsa | From the sign itself |
| D16 Shodasamsa | From Mesha, Simha, Dhanu for movable, fixed, dual signs |
| D20 Vimsamsa | From Mesha, Dhanu, Simha for movable, fixed, dual signs |
| D24 Chaturvimsamsa | From Simha in odd signs, Karka in even signs |
| D30 Trimsamsa | Five unequal parts of 5, 5, 8, 7, 5 degrees in odd signs, reversed in even signs |
| D60 Shashtiamsa | 60 parts counted from the sign itself |

D16, D20, D24, D30 and D60 carry a birth time warning on screen.

## 9. Vimshottari Dasha

1. Order and years. Ketu 7, Venus 20, Sun 6, Moon 10, Mars 7, Rahu 18, Jupiter 16, Saturn 19, Mercury 17. Total 120.
2. The starting lord is the lord of the Moon's Nakshatra. The balance is the unfinished fraction of that Nakshatra times the lord's years.
3. Antardasha length is Mahadasha years times Antardasha lord years divided by 120. Pratyantardasha repeats the rule one level down. Each level starts with the lord of its parent.
4. Year length is a mean year of 365.25 days. This is a fixed number of days, not the Sun's actual return.
5. Boundaries are UTC instants. A period includes its start instant and excludes its end instant.
6. All proportions use exact rational arithmetic, so a period's end and the next period's start are the same value.

Other software can differ. A program using a 360 day year drifts by months over a lifetime. A program using the true solar year, which PyJHora does by default, differs from these dates by up to about 5 days. With the same mean year the two agree to the minute.

## 10. Chart facts

| Fact | Convention |
|---|---|
| Dignity | Whole sign. Exaltation sign, Moolatrikona degree range, own sign, then the natural relationship with the sign lord |
| Moolatrikona ranges | Sun Simha 0 to 20. Moon Vrishabha 3 to 30. Mars Mesha 0 to 12. Mercury Kanya 15 to 20. Jupiter Dhanu 0 to 10. Venus Tula 0 to 15. Saturn Kumbha 0 to 20 |
| Relationships | Natural friendships only. Temporary and compound relationships are not applied |
| Rahu and Ketu | No dignity, no lordship, no special aspect, because schools differ |
| Combustion | Longitude distance from the Sun. Moon 12, Mars 17, Mercury 14 (12 retrograde), Jupiter 11, Venus 10 (8 retrograde), Saturn 15 degrees |
| Aspects | Whole sign graha drishti. All planets the 7th. Mars also 4th and 8th. Jupiter 5th and 9th. Saturn 3rd and 10th |
| Benefics | Jupiter, Venus, a waxing Moon, and Mercury when not joined by a natural malefic |
| Vargottama | Same sign in D1 and D9 |
| Transits | Same engine and settings as the birth chart, computed for the present moment. Sade Sati is Saturn in the 12th, 1st or 2nd sign from the natal Moon |

Positions are apparent positions. Some programs use true positions without light time and aberration, which moves a planet by up to about 40 arcseconds.

## 11. Changelog

| Version | Change |
|---|---|
| 0.1.0 | Initial conventions for Phase 2 |
| 0.3.0 | Divisional charts, Vimshottari Dasha, chart facts and transits |
| 0.6.0 | No convention changed. The tradition label reads `parashari` in place of `south_indian_parashari`. The label is part of the fingerprint, so fingerprints differ from 0.5.0 while every position, division and date is identical. Divisional charts D12, D20 and D24 are spelled Dvadasamsa, Vimshamsa and Chaturvimshamsa. |
| 0.5.0 | No convention changed. Supported birth years stated as 1201 to 2399, because the data files begin on 8 January 1200. A birth in the future is refused. Coordinates with no country time zone now carry a warning. The scan for future sign changes of Saturn, Jupiter and Rahu is shared per UTC day, which can move a reported sign change by under 2 minutes, inside its stated precision. Lahiri is confirmed as the Indian Astronomical Ephemeris definition, 23 degrees 15 minutes 00.658 seconds true ayanamsha on 21 March 1956. See `docs/ASTRONOMICAL_VALIDATION.md` |
