# Testing and Validation

Governing document. A feature is not complete until its tests are listed here and pass.

## 1. How to run

```
cd backend
python -m pytest -q
```

## 2. Current result (version 0.6.0)

870 passed, 0 failed, 1 skipped on the branch `refinement`. The generated list is in `docs/END_TO_END_TEST_REPORT.md`. The paragraphs below describe the suites that existed before 0.6.0. `tests/test_refinement.py` and the rewritten `tests/test_regression_browser.py` are described in `docs/REFINEMENT_REPORT.md`.

### Earlier result

| Suite | Tests | Passed | Skipped |
|---|---|---|---|
| `test_zodiac_boundaries.py` | 261 | 261 | 0 |
| `test_time_resolution.py` | 12 | 12 | 0 |
| `test_astronomy_independent.py` | 102 | 102 | 0 |
| `test_birth_identity.py` | 10 | 9 | 1 |
| `test_dasha.py` | 120 | 120 | 0 |
| `test_vargas.py` | 70 | 70 | 0 |
| `test_analysis_rules.py` | 47 | 47 | 0 |
| `test_consult.py` | 47 | 47 | 0 |
| `test_reference_pyjhora.py` | 4 | 4 | 0 |
| `test_web_interface.py` | 6 | 6 | 0 |
| `test_privacy.py` | 8 | 8 | 0 |
| `test_regression_api.py` | 91 | 91 | 0 |
| `test_regression_browser.py` | 21 | 21 | 0 |
| `test_fixture_chennai.py` | 10 | 10 | 0 |
| Total | 809 | 808 | 1 |

The 1 skipped test is the golden chart comparison, which waits for human entered reference charts (section 5).

The last three suites were added in the December 2026 audit. `docs/END_TO_END_TEST_REPORT.md` lists them test by test and is generated from a real run.

    cd backend
    python -m pytest --junitxml=/tmp/junit.xml
    python tools/make_test_report.py /tmp/junit.xml

Optional tools widen the run. Tests that need a missing tool are skipped, never passed.

1. Playwright with Chrome runs the 23 browser tests. `pip install playwright`.
2. PyJHora runs the 4 reference tests and 1 fixture test. `pip install --no-deps PyJHora`, then `pip install geocoder geopy pytz python-dateutil numpy pandas`.
3. PyMeeus runs the independent astronomy tests. It is in `requirements.txt`.

## 3. What each suite proves

| Suite | Claim proven | Independent of the engine |
|---|---|---|
| Zodiac boundaries | All 27 Nakshatra starts, all 108 Pada starts and all 12 sign starts classify correctly at the boundary, just before and just after. Full circle sweep at 1 arcminute has no gap or skip | Yes. Pure arithmetic |
| Time resolution | Historical offsets (India 1943 at +06:30, US war time 1943), daylight saving gap rejected, repeated hour needs a choice, local mean time flagged, coordinates map to the right zone | Yes. IANA data |
| Astronomy | Sun within 0.001 deg and Moon within 0.005 deg of PyMeeus. Mercury to Saturn within 0.01 deg of VSOP87. Sun at published equinox and solstice instants. Elongation at published new and full moons. Ascendant within 0.01 deg of a first principles formula at 6 latitudes. Lahiri value and its spacing from KP and Raman | Yes. PyMeeus shares no code with Swiss Ephemeris |
| Web interface | Pages and assets are served. The frontend holds no calculation code. In a real browser, every value on the confirmation screen, the chart and the table equals the API value, all 12 sign boxes sit in their South Indian positions, each planet sits in exactly one box, the Lagna box is marked, and no screen overflows at 375 or 768 pixels wide | Compares the screen against the API |
| Privacy | The frontend contacts no third party host, stores inputs under one browser key with a delete path, a calculation writes no file into the project, the ignore rules block images, PDFs, spreadsheets, CSV exports, databases and secrets, and only product file types are tracked by Git | Yes |
| Dasha | All 27 birth stars at start, middle and end. Correct starting lord and balance. 9, 81 and 729 periods with no gap or overlap at any level. Two hand worked examples. Boundary instant convention | Yes. Pure arithmetic |
| Divisional charts | 54 hand worked cases across all 12 divisional rules. Navamsa equals the Pada sequence. Equal part charts change exactly at their boundaries | Yes |
| Chart facts and rules | 34 dignity cases, lordship, aspects, combustion orbs, Moon phase. Each yoga has a firing case and a non firing case | Yes |
| Consultation | A multi part question is answered part by part in plain words. Timing windows are real Antardashas with correct ages. Ratings carry an everyday meaning. Routing, declined topics, fixed fallback sentence, depth changes wording but not facts, and the verifier over 25 random charts | Checks every answer against the record |
| Reference library | Against PyJHora on random charts. 60 charts of longitudes and Lagna within 1.5 arcminutes. 80 charts times 12 divisional charts times 10 points, all 9600 placements equal. 4860 Dasha periods equal to within 2 minutes under the same year convention | Yes. Separate implementation of the Jyotisha layer |
| Birth identity | Record completeness, internal consistency, exact reproducibility, fingerprint behavior, boundary warnings, API status codes | Partly |

Tolerances in the astronomy suite are set by the accuracy of the reference (PyMeeus), not by the engine. Swiss Ephemeris itself is far more precise.

## 3a. Large reference run

`python tools/verify_reference.py 1000` compares 1000 random charts with PyJHora. Result on December 9, 2026.

| Comparison | Count | Result |
|---|---|---|
| Longitudes and Lagna | 10000 | Worst difference 60.6 arcseconds. PyJHora uses true positions and this engine uses apparent positions |
| Same sign | 10000 | 9998 equal. The 2 others lie within 1 arcminute of a sign boundary |
| Same Nakshatra | 10000 | 9996 equal. The 4 others lie within 1 arcminute of a boundary |
| Divisional chart placements | 120000 | 0 mismatches |
| Dasha periods, same mean year | 16200 | 0 wrong lords. 16119 within 2 minutes. Worst 28 minutes, on one chart |

The owner also checked one Kundli by hand against a known horoscope and confirmed it correct.

## 4. What is not yet proven

1. Agreement with the Jagannatha Hora program and Drik Panchang on full charts entered by a person. The PyJHora comparison is strong evidence for the calculation layer, but it is a library, not the reference program an astrologer uses.
2. Agreement with the Rashtriya Panchang.
3. Dates before 1201 or after 2399 are rejected with a clear message. See tests REG 006 and REG 007.
4. Geocoding of places with population under 15000.
5. That any reading matches what a practicing astrologer would say. No expert has reviewed one.
6. That any rule matches its classical source. No verse has been checked.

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
| 100 percent pass on Dasha sequence and continuity | Met |
| Zero fabricated source references | Met. No citation is shown and a test enforces it |
| Zero unsupported planetary facts in interpretations | Met on the verifier test (over 3000 statements, 0 mismatches) |
| Blind benchmark with 3 practitioners, a source reviewer and a calculation reviewer | Phase 9 |

These are engineering targets. They do not show that astrological predictions are objectively correct.

## 7. Gate

The original gate said later phases wait for 50 golden charts. The owner chose to build the remaining features before that gate was met. In its place.

1. The PyJHora comparison now covers the calculation layer automatically on every run.
2. The Methodology page states that the readings have not been reviewed by a practicing astrologer.
3. The gate still applies to one thing. The product must not be described as validated against reference software or as expert level until section 5 holds 50 passing rows and an expert review has taken place.
