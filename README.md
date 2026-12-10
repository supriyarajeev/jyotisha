# My Janma Patrika

Calculation first Parashari Jyotisha platform. Your Vedic birth chart, understood in depth. Version 0.8.0. Birth chart calculation, 13 divisional charts, Vimshottari Dasha to three levels, chart facts and yogas, transits, a rule based question and answer screen, and lessons, all in a web interface.

Readings come from a deterministic rule engine. No AI model is used and no data leaves the machine. No rule has a verified classical citation yet and no astrologer has reviewed the readings.

Licensed under the GNU Affero General Public License version 3. See `LICENSE` and `LICENSING.md`.

## Governing documents

| File | Governs |
|---|---|
| `CALCULATION_CONVENTIONS.md` | Every astronomical and astrological convention |
| `ANTI_HALLUCINATION.md` | What may and may not be shown to a user |
| `ASTROLOGY_RULES.md` | Admission of classical rules and sources |
| `TESTING.md` | Tests, acceptance targets and phase gates |
| `LICENSING.md` | Swiss Ephemeris licensing decision |
| `DEPLOYMENT.md` | Putting it online and operating it |
| `PRIVACY.md` | What data is handled and where |
| `USER_GUIDE.md` | How to use the application |
| `docs/REGRESSION_AUDIT.md` | The December 2026 audit. Baseline, defects, changes, rule audit, performance and security |
| `docs/END_TO_END_TEST_REPORT.md` | Every test with its result |
| `docs/ASTRONOMICAL_VALIDATION.md` | Independent check of one fixed chart, number by number |
| `docs/UX_AUDIT.md` | Interface review at three screen sizes |
| `docs/KNOWN_ISSUES.md` | What remains open |

## Run locally

Requires Python 3.10 or newer (tested on 3.13). The Python 3.9 that ships with macOS is too old.

```
git clone https://github.com/supriyarajeev/my-janma-patrika.git
cd my-janma-patrika/backend
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python -m jyotisha.cli --date 1990-01-15 --time 06:30 --place Bengaluru --country IN
uvicorn jyotisha.api:app --reload
```

The test line should end with `679 passed, 4 skipped` (or `685 passed, 1 skipped` with the optional test tools in `TESTING.md`).

## Use the web interface

After the `uvicorn` line, open `http://127.0.0.1:8000` in a browser. Enter a date, a place and a time, confirm the birth identity, and the overview, Rāśi chart and planetary table appear. Stop the server with Control+C. Interactive API documentation is at `http://127.0.0.1:8000/docs`.

No secrets are needed for Phase 1 and Phase 2. `.env.example` lists the variables later phases will use. Copy it to `.env` for local values. `.env` is ignored by Git.

Docker alternative.

```
docker build -t my-janma-patrika backend
docker run -p 8000:8000 my-janma-patrika
```

## Privacy

Only the product is public. User data is never part of this repository. The app keeps birth details in the user's browser and writes nothing into the project folder, and automated tests enforce that.

Real birth details do not belong in this repository. The golden chart file should hold only public figures or consenting people. Rows for private individuals go in a file named `private_*.csv` in the same folder, which Git ignores.

## Status

| Item | State |
|---|---|
| Date, time, place input with offline geocoding and candidate confirmation | Working, tested |
| Historical time zone, daylight saving gap and fold handling | Working, tested |
| UTC, Julian Day (UT and TT), Delta T | Working, tested |
| Sidereal longitudes for 9 grahas, Lahiri default, KP and Raman optional | Working, tested against an independent source |
| Mean node default, true node optional | Working, tested |
| Lagna, whole sign houses | Working, tested against a first principles formula |
| Janma Rashi, Nakshatra, Pada, Nakshatra lord | Working, 100 percent boundary pass |
| Reproducible calculation record with fingerprint | Working, tested |
| HTTP API and command line tool | Working, tested |
| Web interface (landing, birth form with city type ahead, confirmation, overview, Rāśi chart in the fixed sign layout, planetary table, settings) | Working, tested in a real browser at desktop, tablet and phone widths |
| Birth details saved in the browser only, with delete | Working, tested |
| 13 divisional charts with the method shown for each | Working, 9600 placements equal to PyJHora |
| Vimshottari Dasha, Mahadasha to Pratyantardasha, running period, five year view | Working, 100 percent continuity, equal to PyJHora under the same year convention |
| Dignity, combustion, lordship, aspects, conjunctions, exchanges, Vargottama | Working, tested |
| 15 named rules including 12 yogas | Working, each with a firing and non firing test. All unverified as to source |
| Transits, slow planet sign changes, Sade Sati | Working |
| Ask Jyotisha. 16 life themes, planets, Dasha, outlook, yogas, overview, four depths, follow ups | Working. Verifier test over 3000 statements |
| Learn Jyotisha. 11 lessons built from the user's chart | Working |
| Plain English answers organised by 16 life themes, each with what tradition expects, what helps, what to watch and timing | Working, tested |
| Planetary positions and Dasha periods (main, sub and sub sub) as tables inside answers | Working, tested |
| Download Kundli as a PDF with both charts, planets, Dasha periods and the reading | Working, tested in a real browser |
| Public deployment guards. Rate limit, security headers, no result caching, no access log, privacy page | Working, tested |
| Deployment files for Render and Docker | Written. The start command is tested. The Docker image has not been built here |
| Comparison with the Jagannatha Hora program and Drik Panchang by hand | Not done. Harness ready, 0 rows entered |
| Verified classical verse citations | Not done. Needs a source reviewer |
| Review of readings by practicing astrologers | Not done |
| Language model phrasing layer | Not built. Would be opt in because it sends chart data to a provider |
| Bhava chart, Shadbala, Ashtakavarga, other Dasha systems, Jaimini | Not built |
| PostgreSQL persistence | Schema drafted, not wired or tested |
| Docker image | Dockerfile written, not built or tested here |
| Online hosting | Ready to deploy. See `DEPLOYMENT.md`. Not deployed by the build session |
| Sign in and server side profiles | Not built. Not needed, since nothing is stored on the server |

## Known limitations

1. Place search covers cities above 15000 population. Smaller places need latitude and longitude.
2. Before 1970 the time zone history is reliable only for each zone's reference city. The engine warns on every such chart.
3. Birth years 1201 to 2399 are supported. The bundled ephemeris files begin on 8 January 1200, so 1200 is excluded to keep whole years.
4. No hand entered golden chart comparison has been run yet. See `TESTING.md` section 5.
4a. Readings are rule based counts of supporting and opposing factors. They do not weigh factors the way an experienced astrologer does.
5. Structural tables (sign lords, Nakshatra lords) have no verified verse level source record yet.
6. There is no sign in. Nothing is stored on the server, so anyone with the link can use it.
7. Feedback goes to the public GitHub issues page.

## Next steps

1. Have a practicing astrologer review 20 readings and the rule conditions.
2. Verify sources for the 15 rules and add citations only where verified.
3. Enter 50 golden charts by hand from reference software.
4. Sign in, invite only access and a database, then hosting.

## Usage analytics

Optional and off by default. Event names, counting rules and privacy limits are in `docs/ANALYTICS.md`. Keep those names stable so past counts remain comparable.
