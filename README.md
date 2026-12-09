# Jyotisha

Calculation first South Indian Parashari Jyotisha platform. Version 0.2.0 covers the foundation, the birth calculation engine and a web interface with the South Indian chart. There is no interpretation or prediction code yet, by design.

Licensed under the GNU Affero General Public License version 3. See `LICENSE` and `LICENSING.md`.

## Governing documents

| File | Governs |
|---|---|
| `CALCULATION_CONVENTIONS.md` | Every astronomical and astrological convention |
| `ANTI_HALLUCINATION.md` | What may and may not be shown to a user |
| `ASTROLOGY_RULES.md` | Admission of classical rules and sources |
| `TESTING.md` | Tests, acceptance targets and phase gates |
| `LICENSING.md` | Swiss Ephemeris licensing decision |

## Run locally

Requires Python 3.10 or newer (tested on 3.13). The Python 3.9 that ships with macOS is too old.

```
git clone https://github.com/supriyarajeev/jyotisha.git
cd jyotisha/backend
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python -m jyotisha.cli --date 1990-01-15 --time 06:30 --place Bengaluru --country IN
uvicorn jyotisha.api:app --reload
```

The test line should end with `393 passed, 3 skipped` (or `395 passed, 1 skipped` when Playwright and Chrome are installed).

## Use the web interface

After the `uvicorn` line, open `http://127.0.0.1:8000` in a browser. Enter a date, a place and a time, confirm the birth identity, and the dashboard, South Indian chart and planetary table appear. Stop the server with Control+C. Interactive API documentation is at `http://127.0.0.1:8000/docs`.

No secrets are needed for Phase 1 and Phase 2. `.env.example` lists the variables later phases will use. Copy it to `.env` for local values. `.env` is ignored by Git.

Docker alternative.

```
docker build -t jyotisha-backend backend
docker run -p 8000:8000 jyotisha-backend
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
| Web interface (landing, birth form with city type ahead, confirmation, dashboard, South Indian chart, planetary table, settings) | Working, tested in a real browser at desktop, tablet and phone widths |
| Birth details saved in the browser only, with delete | Working, tested |
| Comparison with Jagannatha Hora and Drik Panchang | Not done. Harness ready, 0 rows entered |
| PostgreSQL persistence | Schema drafted, not wired or tested |
| Docker image | Dockerfile written, not built or tested here |
| Sign in, invite only access, server side profiles | Not started |
| Online hosting | Not started |
| Divisional charts, dignity, combustion, aspects | Not started |
| Vimshottari Dasha | Phase 4, not started |
| Rule library, interpretation, conversation, learning mode | Phases 5 to 8, not started |

## Known limitations

1. Place search covers cities above 15000 population. Smaller places need latitude and longitude.
2. Before 1970 the time zone history is reliable only for each zone's reference city. The engine warns on every such chart.
3. Bundled ephemeris files cover years 1200 to 2399.
4. No golden chart comparison has been run yet. See `TESTING.md` section 5.
5. Structural tables (sign lords, Nakshatra lords) have no verified verse level source record yet.
6. The web interface has no sign in yet. It is meant to run on your own computer until access control is added.
7. Feedback goes to the public GitHub issues page.

## Next steps

1. Enter 50 or more golden charts and clear the gate in `TESTING.md` section 7.
2. Sign in, invite only access and a database, then hosting.
3. Navamsa with a documented method.
4. Phase 4. Vimshottari Dasha with continuity tests.
