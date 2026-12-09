# Testing and Validation

Governing document. A feature is not complete until its tests are listed here and pass.

## 1. How to run

```
cd backend
python -m pytest -q
```

## 2. Current result (version 0.2.0)

| Suite | Tests | Passed | Skipped |
|---|---|---|---|
| `test_zodiac_boundaries.py` | 261 | 261 | 0 |
| `test_time_resolution.py` | 12 | 12 | 0 |
| `test_astronomy_independent.py` | 102 | 102 | 0 |
| `test_birth_identity.py` | 10 | 9 | 1 |
| `test_web_interface.py` | 6 | 6 | 0 |
| `test_privacy.py` | 5 | 5 | 0 |
| Total | 396 | 395 | 1 |

The 1 skipped test is the golden chart comparison. It waits for human entered reference charts (section 5).

Two of the web interface tests drive a real Chrome browser through Playwright. On a machine without Playwright they are skipped, and the totals read 393 passed, 3 skipped. To run them, `pip install playwright` and have Chrome installed.

## 3. What each suite proves

| Suite | Claim proven | Independent of the engine |
|---|---|---|
| Zodiac boundaries | All 27 Nakshatra starts, all 108 Pada starts and all 12 sign starts classify correctly at the boundary, just before and just after. Full circle sweep at 1 arcminute has no gap or skip | Yes. Pure arithmetic |
| Time resolution | Historical offsets (India 1943 at +06:30, US war time 1943), daylight saving gap rejected, repeated hour needs a choice, local mean time flagged, coordinates map to the right zone | Yes. IANA data |
| Astronomy | Sun within 0.001 deg and Moon within 0.005 deg of PyMeeus. Mercury to Saturn within 0.01 deg of VSOP87. Sun at published equinox and solstice instants. Elongation at published new and full moons. Ascendant within 0.01 deg of a first principles formula at 6 latitudes. Lahiri value and its spacing from KP and Raman | Yes. PyMeeus shares no code with Swiss Ephemeris |
| Web interface | Pages and assets are served. The frontend holds no calculation code. In a real browser, every value on the confirmation screen, the chart and the table equals the API value, all 12 sign boxes sit in their South Indian positions, each planet sits in exactly one box, the Lagna box is marked, and no screen overflows at 375 or 768 pixels wide | Compares the screen against the API |
| Privacy | The frontend contacts no third party host, stores inputs under one browser key with a delete path, a calculation writes no file into the project, the ignore rules block images, PDFs, spreadsheets, CSV exports, databases and secrets, and only product file types are tracked by Git | Yes |
| Birth identity | Record completeness, internal consistency, exact reproducibility, fingerprint behavior, boundary warnings, API status codes | Partly |

Tolerances in the astronomy suite are set by the accuracy of the reference (PyMeeus), not by the engine. Swiss Ephemeris itself is far more precise.

## 4. What is not yet proven

1. Agreement with Jagannatha Hora and Drik Panchang on full charts. No such comparison has been run. The harness exists and is empty.
2. Agreement with the Rashtriya Panchang.
3. Behavior for dates before 1200 or after 2399 (outside the bundled data files).
4. Geocoding of places with population under 15000.
5. Anything about interpretation. None exists.

## 5. Golden charts (action needed from a human)

File `backend/tests/golden/reference_charts.csv`. One row per chart. Target is 50 to 100 rows.

1. Configure the reference program to Lahiri, mean node, and note whether it shows mean or nutation inclusive ayanamsha.
2. Enter birth data and copy Janma Rashi, Nakshatra, Pada, Lagna, and the Moon and Lagna longitudes in decimal degrees.
3. Record the program name and version in `source` and its settings in `source_settings`.
4. Default tolerance is 1 arcminute. Sign, Nakshatra and Pada must match exactly.

Required mix. Indian cities, international cities, births before 1970, births within 10 minutes of midnight, births on daylight saving transition days, births within 1 degree of a Lagna boundary, births within 0.25 degree of a Nakshatra boundary.

No single program is treated as the authority. A disagreement is investigated and its cause written down (convention difference or defect).

## 6. Acceptance targets

| Target | Status |
|---|---|
| 100 percent pass on Nakshatra and Pada boundary tests | Met |
| Reproducible chart output | Met |
| Positions agree with an independent astronomical source | Met at the stated tolerances |
| 50 or more golden charts agree within 1 arcminute | Not started |
| 100 percent pass on Dasha sequence and continuity | Phase 4 |
| Zero fabricated source references | Phase 5 onward. Trivially true today (zero references exist) |
| Zero unsupported planetary facts in interpretations | Phase 7 |
| Blind benchmark with 3 practitioners, a source reviewer and a calculation reviewer | Phase 9 |

These are engineering targets. They do not show that astrological predictions are objectively correct.

## 7. Gate

Phase 3 and later may start only after section 5 holds at least 50 passing rows. Prediction features may not start before that gate and the Phase 4 Dasha gate are both met.
