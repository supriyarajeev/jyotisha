# Regression audit

Audit date 9 December 2026. Product My Janma Patrika. Branch `audit-improvements`, based on `main` at commit `1688c11`.

Companion reports. `END_TO_END_TEST_REPORT.md` for every test and its result. `ASTRONOMICAL_VALIDATION.md` for the independent calculation check. `UX_AUDIT.md` for the interface review. `KNOWN_ISSUES.md` for what remains open.

## 1. Baseline, recorded before any change

### 1.1 Repository and deployment

| Item | Finding | How it was established |
|---|---|---|
| Canonical repository | `github.com/supriyarajeev/my-janma-patrika` | Cloned during the audit. The live site linked to it |
| Branch `main` on GitHub | Commit `1688c11`, "Rename to My Janma Patrika", 9 December 2026 | `git log` on the clone |
| History on GitHub | 4 commits | `git log` on the clone |
| Live site | `https://my-janma-patrika.onrender.com` | Fetched. Title and header read "My Janma Patrika" |
| Deployed commit | Consistent with `1688c11` | Inferred. The live page carried the title, link preview text and repository link that first appear in that commit. The Render dashboard, which states the commit exactly, was not readable from the audit environment |
| Audit workspace against `main` | Identical except for the unpushed visit counter change (6 files) | `diff -rq` |
| Hosting | Render Blueprint, one Docker web service, free plan, `autoDeploy` on | `render.yaml` |

### 1.2 Repository link discrepancy

The GitHub repository was renamed twice on 9 December, `jyotisha` to `Vedic-Astrology-Reading` to `my-janma-patrika`. GitHub forwards the old names, so Render keeps building. Render may still display an older name for its connected repository, which is the likely source of the reported mismatch.

Resolution. `my-janma-patrika` is canonical. Every link inside the product and its documents uses that name. One manual check remains for the owner, listed in `KNOWN_ISSUES.md` as K 05. Open the service in Render, then Settings, and confirm the repository shown is `supriyarajeev/my-janma-patrika`. Reconnect it if an older name appears.

### 1.3 Inventory

| Layer | Count | Items |
|---|---|---|
| Screens | 5 views, 7 tabs | Landing, birth form, confirmation, application, privacy. Tabs Dashboard, My Kundli, Planetary Positions, Dasha, Ask My Astrologer, Learn Jyotisha, Settings |
| API endpoints at baseline | 10 | `GET /`, `/v1/health`, `/v1/conventions`, `/v1/locations/search`, `/v1/topics`. `POST /v1/birth-identity`, `/v1/chart`, `/v1/ask`, `/v1/learn`, `/v1/report.pdf` |
| Calculation modules | 9 | `zodiac`, `timeres`, `geocoding`, `ephemeris`, `birth`, `dasha`, `vargas`, `analysis`, `transits` |
| Interpretation modules | 5 | `rules`, `reading`, `consult`, `learn`, `report` |
| Divisional charts | 13 | D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D30, D60. All implemented |
| Rules | 15 | 12 yogas, Vargottama, 2 Lagna lord rules. All marked unverified |
| Life areas | 16 | Health through spiritual life |
| Tests at baseline | 686 passed, 1 skipped | `pytest`, 27.6 s. The skip is the empty hand entered reference set |
| Libraries | pyswisseph 2.10.3.2, FastAPI 0.166, Pydantic 2.13, ReportLab 5.0, timezonefinder 9.2, geonamescache 3.0, tzdata 2026.6 | `pip list` |

### 1.4 Baseline behaviour measured

| Measure | Baseline |
|---|---|
| Console errors across 14 screens at 3 widths | 0 |
| Failed network requests | 0 |
| Screens that scroll sideways | 2 of 42, both at tablet width |
| Chart calculation, median | 115 ms |
| 100 charts sent 20 at a time | 19.6 s, 5.1 per second |
| Chart response size | 108.6 KB, uncompressed |
| Future birth date | Accepted |

## 2. Defects found

Severity scale. Critical means wrong chart values or exposed personal data. High means a wrong result accepted or a main screen unusable. Medium means misleading or degraded. Low means cosmetic or minor.

| ID | Severity | Area | Defect | Root cause | Status | Proof |
|---|---|---|---|---|---|---|
| D 01 | High | Data integrity | A birth date in the future was accepted and a full chart returned | No date check on the server. The form had validation switched off | Fixed | REG 004, REG 005, E2E 004 |
| D 02 | High | Mobile and tablet | At 820 px the Kundli and Planetary Positions pages were 1019 px wide and scrolled sideways | The 11 column table switched to cards only below 720 px | Fixed | E2E 009 |
| D 03 | Medium | Security | A date before the data range returned error 503 and showed a server folder path | The engine error text was passed to the visitor | Fixed | REG 006, REG 054 |
| D 04 | Medium | Calculation range | Documents said 1200 onward. 1 to 7 January 1200 failed | The data files begin on 8 January 1200 in the modern calendar | Fixed. Range is now whole years 1201 to 2399 | REG 006, REG 007 |
| D 05 | Medium | Kundli | Text in the centre of the chart was cut off when the chart was narrow | Text size followed the window width, not the chart width | Fixed | E2E 009 |
| D 06 | Medium | Ask | "Which rules support this?" returned the same visible answer as the first question | The focus changed only a hidden technical section | Fixed | REG 048, E2E 012 |
| D 07 | Medium | Ask | Unrelated text typed mid conversation repeated the previous topic's reading | Any unknown text was treated as a follow up | Fixed | REG 061, E2E 012 |
| D 08 | Medium | Interpretation | The yoga answer named each yoga but did not show the chart facts that satisfy it | Evidence existed only in the API field | Fixed. A table shows rule beside evidence | REG 051 |
| D 09 | Medium | Interpretation | A yoga was shown with no mention of weakening factors such as a debilitated or combust planet | Not implemented | Fixed. Stated beside the yoga. The yoga is still listed | REG 037, REG 040 |
| D 10 | Medium | Error handling | After the host sleeps, a request failed with no retry and no explanation. A returning visitor saw the landing page, then a sudden jump. A failed reopen was silent | No retry, no waiting state | Fixed | E2E 013 to E2E 016 |
| D 11 | Medium | Performance | Each request repeated a 5 year scan of the sky, 690 position calls | The scan was done per request although it does not depend on the birth | Fixed. 115 ms to 17 ms | REG 062, REG 063 |
| D 12 | Medium | Landing page | The first screen did not show what a visitor gets, the steps, or a chart | Design gap | Fixed | E2E 001 |
| D 13 | Low | Input validation | Place name had no length limit | Missing limit | Fixed. 120 characters | REG 020 |
| D 14 | Low | Ask | A question of spaces only was accepted | Length was checked before trimming | Fixed | REG 044 |
| D 15 | Low | Ask | An unknown depth value was silently accepted | No pattern on the field | Fixed | REG 046 |
| D 16 | Low | Time zone | Coordinates at sea or near a pole used a longitude based zone without saying so | No warning | Fixed. Warning added | REG 019 |
| D 17 | Low | Mobile | Navigation wrapped onto 3 rows on a phone | Wrapping flex row | Fixed. One row that scrolls | E2E 009 |
| D 18 | Low | Wording | The connection error said "Check that it is running", which is developer wording | Left over text | Fixed | Code review |
| D 19 | Low | Design | Side by side cards were offset by 20 px | A stacking margin applied inside grids | Fixed | Screens compared |
| D 20 | Low | Performance | Responses were sent uncompressed | No compression | Fixed. 111 KB to 17 KB | REG 064 |
| D 21 | Low | Dashboard | A list of beta features sat above the readings on the dashboard | Layout | Fixed. Moved to Settings, not removed | E2E 017 |

Totals. Critical 0. High 2. Medium 10. Low 9. All 21 fixed on this branch.

No defect was found in any calculated value. No chart value changed as a result of this audit, with one bounded exception that is not a natal value. D 11 changes the instant of a slow planet's future sign change by less than 2 minutes, which is within the stated precision of that feature. REG 062 holds it there.

## 3. Changes implemented

Ranked by the priority order in the brief.

| Rank | Priority | Change | Files |
|---|---|---|---|
| 1 | Calculation correctness | None needed. Independent validation found no discrepancy that is not explained | `tools/validate_fixture.py`, `tests/test_fixture_chennai.py` |
| 2 | Data integrity | Future dates rejected. Supported years stated and enforced as 1201 to 2399. Place name limited. Blank questions and unknown depths rejected | `api.py`, `web/app.js` |
| 3 | Birth identity workflow | Form names the missing or invalid detail. Rejecting the identity returns to the form with values kept. Covered by tests | `web/app.js`, tests |
| 4 | Navigation and actions | Dashboard shortcuts open a reading in one tap. Returning visitors get a loading state. Failed reopen offers Try again | `web/app.js` |
| 5 | Misleading interpretation | Weakening factors stated beside yogas. Yoga evidence table. Follow ups give focused answers. Unrelated text no longer repeats a reading | `rules.py`, `consult.py` |
| 6 | Mobile usability | No sideways scroll at any width. Chart text scales with the chart. One line navigation | `web/styles.css` |
| 7 | Design consistency | New landing page with steps, live sample chart, feature list and method. Calculation and interpretation labelled apart on the dashboard. Card alignment | `web/app.js`, `web/styles.css` |
| 8 | Performance and errors | Shared sky scan. Compression. Automatic retry. Waiting notice. Clean error messages with no server detail | `transits.py`, `api.py`, `web/app.js` |

Requested by the owner in the same brief.

| Request | Done |
|---|---|
| Add "Developed by Supriya Rajeev" | Site footer and PDF footer |
| Make the landing page intuitive | See rank 7 and `UX_AUDIT.md` |
| Remove the source code link | Removed from the footer. See K 07 in `KNOWN_ISSUES.md` for the licence point this raises |

New endpoint. `GET /v1/sample` returns the engine's real output for an invented birth, for the landing page preview. It takes no input and returns no visitor data.

Nothing was removed. The beta feature list moved from the dashboard to Settings.

## 4. Rule and interpretation audit

Each rule was read against the commonly taught definition and exercised with hand built charts, both where it should fire and where it should not.

| Rule | Required conditions in code | Fires on conjunction or a good looking placement alone | Evidence exposed | Finding |
|---|---|---|---|---|
| Hamsa and the other 4 Mahapurusha yogas | Planet in own sign, Moolatrikona or exaltation, and in house 1, 4, 7 or 10 from the Lagna | No. REG 034 tests dignity without kendra, kendra without dignity, and a friendly sign in a kendra | Yes | Correct. Combustion now noted |
| Budhaditya | Sun and Mercury in the same sign | Same sign is the definition. Adjacent signs do not fire, REG 035 | Yes, with combustion stated | Correct. Fires in many charts by nature. No strength grading |
| Dhana | Lords of two different houses among 2, 5, 9, 11 linked by conjunction, mutual aspect or exchange | No. REG 036 | Yes | Correct as defined. The Lagna lord is not counted, which some teachers include. Recorded as K 03 |
| Viparita Raja | Lord of 6, 8 or 12 placed in 6, 8 or 12. Named Harsha, Sarala or Vimala | No. REG 037 | Yes | Correct. Conflict with a strained Lagna lord is now stated |
| Parivartana | Two planets each in a sign ruled by the other. Classed Maha, Khala or Dainya | No. REG 038 | Yes | Correct |
| Raja | Kendra lord linked to trikona lord, or one planet ruling both | No | Yes, with houses ruled | Correct as defined. The Lagna counts as both kendra and trikona, so it fires often. No strength grading. K 03 |
| Gajakesari | Jupiter in house 1, 4, 7 or 10 counted from the Moon | No | Yes | Correct. Weakening factors now stated |
| Lagna lord strong and weak | Strong in a kendra or trikona and not in an enemy or debilitation sign. Weak in 6, 8, 12 or debilitated | Not applicable | Yes | Correct. The two never fire together, REG 039 |

Supporting tables were checked value by value. Exaltation signs and degrees, Moolatrikona ranges, natural friends and enemies, combustion orbs, special aspects, yogakaraka definition and the benefic and malefic classification all match the commonly taught Parashari values. No error found.

| Audit point | Finding |
|---|---|
| House lordships | Derived from the Lagna sign. Checked against the record in existing tests |
| Planetary dignity | 7 by 12 table tested, plus degree ranges |
| Aspects | Whole sign. 7th for all, Mars 4 and 8, Jupiter 5 and 9, Saturn 3 and 10 |
| Conjunctions | Same sign |
| Dispositors and exchange | Tested |
| Functional benefics and malefics | A simplified lordship scheme, labelled as such in the code and in answers |
| Dasha association | Timing windows are real Antardasha periods of the planets tied to the area. Verified in existing tests |

Verified against a classical text by a reviewer. 0 of 15 rules. Every rule carries the status `unverified`, no answer quotes a verse or names a text (REG 042), and the yoga table says so in its note. This is the largest open item. See K 01.

## 5. Performance, security and deployment

### 5.1 Performance, measured on the audit machine

| Measure | Before | After |
|---|---|---|
| Chart calculation, median | 115.3 ms | 16.7 ms |
| Chart calculation, 95th percentile | 141.4 ms | 19.7 ms |
| Full reading answer, median | 109.9 ms | 18.0 ms |
| Kundli PDF, median | 146.6 ms | 56.6 ms |
| 100 charts sent 20 at a time | 19.6 s, 5.1 per second | 2.2 s, 46.1 per second |
| Chart response over the wire | 108.6 KB | 17.4 KB |
| Landing page, load event | not measured | 80 ms, 5 requests, 99 KB before compression |
| Sample chart drawn | not applicable | 182 ms after navigation |

The Render free plan has a fraction of one processor, so live times will be several times higher. The ratios should hold. Live timing was not possible from the audit environment and is recorded as Blocked.

### 5.2 Cold start

Render's free plan stops the service after about 15 minutes without traffic. The next visit waits up to about a minute while it starts.

| Case | Behaviour now |
|---|---|
| Page already open, service asleep | The request is retried 3 times over about 20 seconds. After 4 seconds a notice explains the wait. E2E 013, E2E 014 |
| Returning visitor | "Opening your saved chart" is shown until the chart is ready. E2E 015 |
| Reopen fails | A message explains and offers Try again. E2E 016 |
| First page load while asleep | The browser waits on a blank tab. The application cannot change this, because the page itself is served by the sleeping service. See K 04 for the options |

### 5.3 Security review

| Item | Finding |
|---|---|
| Secrets | None exist. No API key, no database password, no login |
| Environment variables | `JYOTISHA_RATE_LIMIT_PER_MIN`, `JYOTISHA_EPHE_PATH`, `JYOTISHA_GOATCOUNTER_CODE`. None is secret. The visit counter code is validated against a strict pattern |
| Keys in the browser | None. Checked by test |
| Cross origin access | No CORS headers are sent, so other sites cannot read the API from a browser. REG 053 |
| Security headers | Content Security Policy, no sniff, frame deny, no referrer, permissions policy on every response |
| Input validation | Types, ranges and lengths enforced by Pydantic. Malformed bodies return 422. REG 055 |
| Error detail | No path, stack trace or library name reaches the visitor. REG 054 |
| Markup injection | The page inserts text only and never uses `innerHTML`. A place name containing markup produces a normal PDF. REG 020 |
| Rate limiting | 40 heavy requests per minute per client by default. Verified live at a limit of 10. Requests 11 to 14 returned 429 with Retry After 60. REG 056 |
| Concurrency | 36 identical requests, and 48 requests across 16 different charts, sent in parallel gave correct, unmixed results. REG 057, REG 058 |
| Dependency vulnerabilities | `pip-audit` on `requirements.txt` reported no known vulnerabilities on 9 December 2026 |
| Logging of birth details | The server logs nothing from request bodies. Access logging is off. REG 060 |
| Data retention | No database. Responses carry `no-store`. The shared sky scan added for D 11 holds planet sign changes only and nothing about any birth. REG 062 |
| Outside transmission | The browser sends birth details to this site only. E2E 018. The optional visit counter sends fixed names only |
| Public API exposure | All endpoints are public by design, since there are no accounts. Abuse is limited by the rate limiter only. See K 06 |

## 6. Verification after the changes

| Run | Result |
|---|---|
| Full suite before any change | 686 passed, 1 skipped |
| Full suite after all changes | 809 collected. 808 passed, 0 failed, 1 skipped, in 72 seconds. The skip is the empty hand entered reference set |
| New tests added by the audit | 122. 91 API, 21 browser, 10 astronomical |
| Screens at 3 widths after changes | 0 console errors, 0 failed requests, 0 of 42 scroll sideways |

## 7. Not deployed

Nothing in this audit was deployed. The work is on the branch `audit-improvements` and `main` is untouched. Render builds from `main` only, so the live site still runs commit `1688c11` until the branch is reviewed and merged.

## Version 0.7.0 addendum

| Stage | Change | Tests after the stage |
|---|---|---|
| 1 | Export check before every PDF, clear file names, ZIP of all three, fingerprint on every report | EXP 001 to 003 |
| 2 | Plain language layer. Glossary, planet cards, life area introductions, Dasha explainer | PLN 001 to 004 |
| 3 | Yoga audit with conditions and four classes | YOG 001, YOG 002 |
| 4 | Beginner questions and depth follow ups in Ask Jyotisha | ASK 004, ASK 005 |
| 5 | Downloads tab, term help, three level readings, planet cards on phones | E2E 014 to 016, MOB 001 at 11 sizes |
| 6 | Usage events | GA 001, GA 002 |
| 7 | Background engine wake up | WAKE 001, WAKE 002 |

No calculation convention changed. Every test that existed before 0.7.0 still passes. Counts are in `END_TO_END_TEST_REPORT.md`.
