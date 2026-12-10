# Reference usage audit

Version 0.9.2. December 10, 2026.

## 1. Short answer

| Question | Finding |
|---|---|
| Which classical texts inform the interpretation rules today | **None, verifiably.** No edition of any classical text was consulted in writing or checking any rule |
| How many interpretive rules are verified against a named edition, chapter and verse | **0 of 22** |
| Does a language model receive verified rules before writing a reading | **There is no language model.** Every reading is assembled by fixed rules in the engine |
| Are any readings written from general model knowledge | Not at run time. The rules themselves were written from commonly taught Parashari practice, which is the same weakness in a different place. They are labelled as such |
| Were any displayed references decorative | **No classical reference was displayed anywhere** in the application or the reports. The six texts were named only in two project documents, as work still to be done |
| Are the calculation references real | **Yes.** Swiss Ephemeris and the IANA time zone data are loaded and used for every chart. Positions were checked against NASA JPL Horizons for this audit |

My Janma Patrika must not be described as based on Brihat Parashara Hora Shastra or any other classical text. The Methodology page now says so in plain words.

## 2. Where the six texts appeared before this audit

| File | What it said | Decorative |
|---|---|---|
| `ASTROLOGY_RULES.md` | Lists the six texts and says editions, translators and licensing must be checked | No. A statement of pending work |
| `docs/MASTER_BUILD_PROMPT.md` | Lists them as intended sources | No. A planning document |
| `docs/JYOTISHA_SOURCE_AND_RULE_REGISTER.md` | States that no edition was consulted | No |
| Website, all pages | No mention | Not applicable |
| PDFs | No mention. The method note says no verse is cited | Not applicable |
| Engine code | No mention. Three tests forbid any text name, chapter or verse in an answer | Not applicable |

## 3. The interpretation pipeline, as it runs

| Stage | What it uses | Classical source attached |
|---|---|---|
| Chart facts | Positions, houses, dignities, aspects, Dasha, divisional charts from the calculation engine | Not applicable. Astronomy and arithmetic |
| Yoga detection, `rules.py` | 15 coded rules, each with a machine checked condition | None. All marked unverified |
| Yoga audit, `guide.py` | Each condition shown as met or not, with disputed cases marked | None |
| Life area weighing, `synthesis.py` | 7 principles in a fixed order of weight | None. Six are commonly taught. The order of weight is this application's own convention |
| Wording | Fixed sentences filled with chart facts | None |
| Ask Jyotisha | A keyword router to the same functions | None |

## 4. One real defect found and fixed

The audit found a case where an incomplete rule reached a conclusion.

| | Detail |
|---|---|
| What | A yoga that the condition by condition audit rated "Partially met" or disputed, most often Viparita Raja Yoga when the planet is also the Lagna lord, was still passed to the life area weighing as support |
| Effect | It could count as backing for a label |
| How often | 7 of 900 readings over 60 random charts. None of the 45 readings on the three review charts changed label |
| Fix | A yoga now enters a reading only when the audit establishes it. Others are recorded as "Considered, and not relied on" and shown under the principles of that reading |
| Test | `SRC 002`, `SRC 006` |

## 5. What was built

| Item | Where | Purpose |
|---|---|---|
| Source and rule register | `backend/jyotisha/sources.py` | All 22 rules with id, statement, conditions, exceptions, life areas, school, and empty source, edition, chapter and verse, translator fields. A rule shows a citation only when `verified` is true and all four fields are filled |
| Provenance on every life area reading | `synthesis.py`, `consult.py` | Chart facts used, principles applied, yogas relied on with the facts that met their conditions, what was considered for and against, what was not applied, and how the label was derived |
| "Traditional principles behind this reading" | Life Areas tab, Ask Jyotisha area answers, Comprehensive report | A closed disclosure listing only the principles that reading applied, each with its verification status. With no verified rule, it shows no source and says so |
| Sources and methodology section | Methodology page | Five short groups. Calculation standards, validation, classical texts, interpretation approach, historical context. Not on the homepage |
| `GET /v1/sources` | API | The register, plus the library versions loaded by the running engine, so production can be checked |

The earlier sixth part of the reasoning, "Traditional rules and sources", is replaced by the new disclosure, so the same material is not shown twice.

## 6. Status of every source

### Implemented and used

| Source | Used for | Evidence |
|---|---|---|
| Swiss Ephemeris 2.10.03, through pyswisseph 2.10.3.2, JPL based data files `sepl_12`, `sepl_18`, `semo_12`, `semo_18` | Positions, Ascendant, ayanamsha | Every chart record carries the library version and the model used. Moshier fallback disabled. `SRC 007` |
| IANA Time Zone Database, tzdata 2026.6 | Local time to Universal Time | Python `zoneinfo`. Fremont, California resolves to PDT in July 1990 and PST in January 1990, `GEO 005` |
| GeoNames, through geonamescache 3.0.2 | Places, coordinates, zone names | Bundled. No online lookup |
| Lahiri ayanamsha, mean node, whole sign houses, Vimshottari with a 365.25 day year | Conventions | `CALCULATION_CONVENTIONS.md`, and printed in each report |

### Used for validation only

| Source | Result |
|---|---|
| NASA JPL Horizons, DE441 | 21 longitudes at three instants. Largest difference 0.088 arcsecond. Section 7 |
| Meeus algorithms through PyMeeus | One full fixture. Planets within 0.15 arcsecond, Moon 2.5, Ascendant 5.9. `ASTRONOMICAL_VALIDATION.md` |
| PyJHora 5.0.6 | Signs, Nakshatras, divisional charts and Dasha on random charts. It shares the Swiss Ephemeris, so it is not independent for raw positions |

### Reviewed but not implemented

None. No classical text has been reviewed.

### Planned, nothing verified

Brihat Parashara Hora Shastra. Brihat Jataka. Phaladeepika. Saravali. Jataka Parijata. Uttara Kalamrita. No edition or translator has been selected for any of them.

### Not done

| Check | Why |
|---|---|
| Whole chart comparison with the Jagannatha Hora desktop program | It is a Windows program and was not available to run. A test harness exists with 0 rows entered |
| Whole chart comparison with Parashara's Light | Commercial program, not available |

No claim of equivalence with either program is made.

### Historical context, background only

| Work | Status |
|---|---|
| David Pingree, *Jyotiḥśāstra: Astral and Mathematical Literature*. A History of Indian Literature VI.4. Wiesbaden, Harrassowitz, 1981 | Bibliographic details confirmed from library catalogues. The book was not read for this project. No rule rests on it |
| Audrius Beinorius, "The Followers of the Stars: on the Early Sources and Historical Development of Indian Astrology". Acta Orientalia Vilnensia 4 (2003), 119 to 149 | Bibliographic details and abstract confirmed from the journal's site. Not used for any rule |

These describe the history of the subject. They are not evidence that astrological prediction is valid.

## 7. NASA JPL Horizons comparison

Horizons observer table, quantity 31, apparent ecliptic longitude of date, geocentric (centre 500@399), airless, ephemeris DE441, API version 1.2, retrieved December 10, 2026. The engine's tropical longitude is its sidereal longitude plus the ayanamsha it applied. Differences in arcseconds, engine minus Horizons.

| Body | January 1, 1990, 06:30 UT | June 15, 1975, 06:30 UT | July 4, 2020, 18:00 UT |
|---|---|---|---|
| Sun | +0.048 | +0.048 | +0.048 |
| Moon | +0.046 | +0.044 | +0.048 |
| Mercury | +0.048 | +0.050 | +0.049 |
| Venus | +0.047 | +0.048 | +0.050 |
| Mars | +0.047 | +0.049 | +0.050 |
| Jupiter | +0.051 | +0.045 | +0.058 |
| Saturn | +0.035 | +0.011 | +0.088 |

Largest difference 0.088 arcsecond. A planet moves through a Nakshatra Pada in 3°20′, which is 12,000 arcseconds.

The near constant offset of about +0.048 arcsecond is unexplained. A likely cause is a difference between the precession and nutation models the two systems use for "of date". That was not tested. The larger spread for Jupiter and Saturn is consistent with planet centre against system barycentre, also not tested.

What this check covers. Tropical longitudes of seven bodies. What it does not cover. The Ascendant, the nodes, the ayanamsha value itself, Nakshatra and divisional arithmetic and Dasha dates. Those rest on the Meeus and PyJHora comparisons.

The Horizons values are stored in `tests/test_sources.py` and compared on every test run with a limit of 0.2 arcsecond (`HZN 001`).

## 8. What a reviewer needs to do to verify a rule

1. Choose an edition and translator for one text, and confirm it may legally be quoted or summarised.
2. For one rule in `sources.py`, find the passage. Record source, edition, chapter and verse, and translator.
3. Compare the coded condition and exceptions with the passage. Change the code if they differ.
4. Set `verified` to true. The reading then shows that citation under its principles, and the count on the Methodology page rises.

Until step 4 is done for a rule, the application shows that rule as not yet verified.

## 9. Limits of this audit

| Limit | Detail |
|---|---|
| No classical text was read | The audit establishes absence of verification. It does not verify anything |
| Production was not re-checked for version 0.9.2 | `/v1/sources` exists from this version. After the next push it reports what the live engine has loaded |
| Horizons values were read once and typed into the test | A transcription check was made by recomputing all 21 differences from the stored values |
