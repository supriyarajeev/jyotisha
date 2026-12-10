# Known issues and limits

Version 0.8.0 note. Open items by severity, most important first.

| ID | Severity | Item | Detail in |
|---|---|---|---|
| P 01 | High | No rule has been checked against a classical text. All 15 are recorded as commonly taught and unverified. No practicing astrologer has reviewed readings, yoga rules or wording | `JYOTISHA_SOURCE_AND_RULE_REGISTER.md` |
| P 02 | Medium | Functional benefic and malefic roles are reported and not yet used in counting. Strength is sign dignity only. Assessments count factors without weights | `INTERPRETATION_QUALITY_AUDIT.md` |
| P 03 | Medium | Neecha Bhanga and other cancellations are not evaluated | `YOGA_RULE_VALIDATION_AUDIT.md` |
| P 04 | Medium | Dasha dates on the website are UTC dates | `DASHA_CONSISTENCY_AUDIT.md` |
| P 05 | Medium | The owner's own chart is not a regression fixture, because the repository is public | `DASHA_CONSISTENCY_AUDIT.md` |
| P 06 | Low | Love and Children share the 5th house | `LIFE_AREA_TAXONOMY.md` |
| P 07 | Low | D27, D40 and D45 are not implemented | `VARGA_VALIDATION_AUDIT.md` |
| P 08 | Low | The Kundali has no D9 chart | `PDF_CONTENT_QUALITY_AUDIT.md` |

Version 0.7.0 note. Open items by severity.

| ID | Severity | Item | Detail in |
|---|---|---|---|
| N 01 | High | No practicing astrologer has reviewed the readings, the yoga rules or the plain language text. No rule carries a verified classical citation | `YOGA_VALIDATION.md`, `PLAIN_LANGUAGE_AUDIT.md` |
| N 02 | Medium | Usage events have not been seen in the real GoatCounter dashboard | `ANALYTICS.md` |
| N 03 | Medium | The first visit after a quiet spell waits for the free host to start. The fix is the static site split, proposed and not yet done | `PERFORMANCE_REPORT.md` |
| N 04 | Medium | Not tested on a physical phone, or in Safari or Firefox | `UX_MOBILE_AUDIT.md` |
| N 05 | Medium | Cancellation rules and grading of yoga strength are not implemented. Area ratings count factors without weighting | `INTERPRETATION_AUDIT.md` |
| N 06 | Medium | The owner's own chart is not a regression fixture, because the repository is public | `PDF_QA_REPORT.md` |
| N 07 | Low | Love and Children share the 5th house, so some factor lines coincide | `INTERPRETATION_AUDIT.md` |
| N 08 | Low | Trait descriptions for the 27 Nakshatras are not included | `PLAIN_LANGUAGE_AUDIT.md` |
| N 09 | Low | The site carries no link to its source code, which the Swiss Ephemeris licence asks an operator to offer | Section 1, K 07 |

Version 0.6.0 note. The current list of open items is section 6 of `REFINEMENT_REPORT.md`. Items K 08 and K 11 below were addressed in 0.6.0 (phone layout, measured contrast). The remaining entries still stand.

Audit date 9 December 2026. Branch `audit-improvements`. These items are open after the audit. None affects a calculated chart value. Ranked by importance.

## 1. Open items

| ID | Priority | Area | Issue | Effect | Suggested next step |
|---|---|---|---|---|---|
| K 01 | High | Interpretation | 0 of 15 rules has been checked against a classical text by a reviewer, and no practicing astrologer has reviewed any reading | Readings follow commonly taught rules and are labelled unverified. The product must not be described as expert verified | Engage a practicing South Indian astrologer to review the 15 rules and a sample of readings. Record edition, chapter and verse for each rule in `ASTROLOGY_RULES.md` |
| K 02 | High | Validation | The hand entered reference set is empty, so 1 test is skipped. Jagannatha Hora itself was not run | Comparison rests on PyMeeus and PyJHora. Both are sound, and a second Jyotisha program would add assurance | Enter 20 to 50 charts from Jagannatha Hora on a Windows computer into `backend/tests/golden/reference_charts.csv`. Use invented births only |
| K 03 | Medium | Interpretation | Yogas are present or absent, with no grading of strength. Cancellation rules such as Neecha Bhanga are not implemented. Raja Yoga and Budhaditya fire in a large share of charts. Dhana Yoga does not count the Lagna lord. Shadbala and Ashtakavarga are not implemented | A reading can list a yoga that an astrologer would call weak. Weakening factors are now stated beside it, which reduces the risk | Add strength grading after K 01, so the grading itself is reviewed |
| K 04 | Medium | Hosting | On Render's free plan the first visit after about 15 minutes of quiet waits up to about a minute on a blank tab | First impression for a new visitor arriving by a shared link | Either move to a paid plan, priced on the Render website, or keep the service awake with a free uptime monitor that requests `/v1/health` every 10 minutes |
| K 05 | Medium | Deployment | The exact commit running on Render was inferred from the live page, not read from Render. Render may show an older repository name after two renames | Low risk, since GitHub forwards old names | In Render open the service, then Settings. Confirm the repository reads `supriyarajeev/my-janma-patrika` and note the deployed commit |
| K 06 | Medium | Abuse protection | The rate limiter lives in the memory of one process and identifies a client by network address. It resets on restart. Visitors behind one shared address share one allowance | Enough for a beta. A determined sender could still load the service | Put the site behind a free CDN tier with its own rate limiting when traffic grows |
| K 07 | Medium | Licensing | The source code link was removed from the site at the owner's request. The engine uses the Swiss Ephemeris under the GNU Affero General Public License version 3. That licence asks an operator of a network service to offer its users the source code | A licence compliance question, not a technical one | Either restore a small link, for example on the Privacy and terms page, or buy the Swiss Ephemeris Professional Licence from Astrodienst, which removes the obligation. The repository itself remains public either way. This is not legal advice |
| K 08 | Low | Interface | Three small items. The Kundli tab is about 6000 px tall on a phone. The scrolling navigation row has no hint that it scrolls. Chart centre text is about 8 px tall when the chart is 315 px wide | Cosmetic | Collapse the position list on phones, add an edge fade to the navigation, trim the centre text to 6 lines on small charts |
| K 09 | Low | Dasha | Dasha dates depend on the Moon's position to the arcsecond and on the length of year chosen. This product uses 365.25 days. Other programs use other lengths and can differ by days | Dates can differ from another program by up to about 5 days over a lifetime | Documented in `CALCULATION_CONVENTIONS.md`. A setting for year length could be added |
| K 10 | Low | Time zones | Before 1970 the time zone database is reliable only for the main city of each zone. Local practice in a smaller town may have differed | A wrong offset moves the Lagna | The application already warns on every pre 1970 birth and shows the offset used |
| K 11 | Low | Testing | Browser tests ran in Chrome only. Safari and Firefox were not available in the audit environment. No screen reader walk through and no measured colour contrast | Unknown behaviour on Safari, the default on iPhone | Open the site once on an iPhone and on Firefox. Chart scaling uses container units, supported since Safari 16 and Firefox 110. Older browsers fall back to the previous sizes |
| K 12 | Low | Error handling | The PDF download is not retried automatically. It shows an error and the button can be pressed again | One extra tap after a cold start | Route the download through the same retry helper |
| K 13 | Low | Feedback | "Send feedback" in Settings opens the public GitHub issues page, which needs a GitHub account and shows the repository | Most visitors cannot use it | Replace with an email address or a form chosen by the owner |
| K 14 | Low | API | The depth value `technical` is accepted as an alias of `detailed` and is not listed in `/v1/topics` | None for visitors | Remove the alias in a later version |
| K 15 | Low | Date range | Births in 1200 and earlier, or 2400 and later, are refused | None in practice | None |
| K 16 | Medium | Production | The 502 seen on December 9, 2026 during place entry is fixed in code and tested locally. It has not been observed fixed on production against a real cold start, and Render's logs for the event were not read | The cause of that single 502, a deploy restart or a cold start, is not established | After the push, follow the five steps at the end of `PRODUCTION_502_INVESTIGATION.md`. Check Render Events for that evening |
| K 17 | Low | PDF | The Essential report is three pages for most charts and four for some, depending on the chart and not on the place name. Seen for an invented birth at 51.5 north, 3.2 west | One extra page with little on it | Review the page break rule in `report.py` in a PDF task. Left alone here because this fix was not to touch PDFs |
| K 18 | Low | Places | 1,494 of 34,006 listed cities have no state or province name in the bundled data, and towns under 15,000 people are not listed | Those cities show as City, Country. Small towns need manual coordinates | Bundle the GeoNames first level table directly, and consider the 5,000 population list |
| K 19 | Medium | Interpretation | From version 0.9.0 the life area label is reached by weighing the main factors, not by counting. On three review charts 23 of 45 labels changed | A user who saw an earlier version will see different labels on some areas | See `LIFE_AREAS_INTERPRETATION_REVIEW.md`. Review by a practising astrologer is still outstanding |
| K 20 | Low | PDF | The Comprehensive report is 34 to 36 pages and the Essential 4 to 5 (0.11.0) | Longer downloads | Review length once the wording has been read by users |
| K 21 | High | Sources | 0 of 22 interpretive rules are verified against a classical text. No edition has been selected | The product cannot be described as based on the classical texts | A reviewer with the texts follows section 8 of `REFERENCE_USAGE_AUDIT.md`, one rule at a time |
| K 22 | Medium | Validation | No whole chart comparison with Jagannatha Hora or Parashara's Light | Agreement with those programs is not established | Enter one chart by hand from each program into the existing harness |
| K 23 | Low | Validation | A constant difference of about 0.05 arcsecond from JPL Horizons is unexplained | None in practice | Compare precession and nutation models when time allows |
| K 24 | Medium | Interpretation | Readings are composed by fixed rules from word tables. There is no language model | Two people with similar placements see similar sentences | Widen the tables, or accept an outside model, which would send chart data off the server |
| K 25 | Medium | Interpretation | "How it may show up in life" and "everyday life" lines have not been reviewed by a practising astrologer | They may read as more specific than the tradition supports | Review by an astrologer, one area and one yoga kind at a time |
| K 26 | Low | Yogas | Neecha Bhanga is still not evaluated. A debilitated planet in a yoga is described as needing time | A cancelled debilitation is read as weaker than it should be | Add the cancellation rule once a source is chosen |
| K 27 | Low | Timing | Yoga and area timing uses Vimshottari periods only. Transits are not used | Timing statements are coarse | Add transit checks for Saturn and Jupiter |
| K 28 | Medium | Interpretation | Two different charts share about 28% of whole sentences in the Essential report (0.12.0) | Readers comparing reports will see familiar sentences | Larger sentence tables, or an outside model with the privacy cost that brings |
| K 29 | Low | Interpretation | Only D9 and D10 inform the default reading. D7 and D24 are left out because they shift with small errors in birth time | Children and education readings rest on the birth chart alone | Use them when the birth time is confirmed as exact |
| K 30 | Low | Interpretation | Life stage is taken from age only | A married 22 year old and a single one read alike | Optional questions about circumstances, if the owner wants them |
| K 31 | Medium | Interpretation | The nine planet influence lines ("progress tends to come in steps") are reused in every area with only the opening words changed | They are the most repeated text left in a report | Write them per area, 135 lines, or accept an outside model |
| K 32 | Low | Interpretation | Multi factor patterns describe overall nature only. Life areas combine two to four factors each | Area readings are less synthesised than the overview | Add cross factor patterns per area |

## 2. Tests that could not be run

Reported as Blocked in `END_TO_END_TEST_REPORT.md`. None is counted as passed.

| ID | Test | Why blocked | Who can run it |
|---|---|---|---|
| B 01 | Comparison with Jagannatha Hora | Windows desktop program, not available | Owner, on a Windows computer |
| B 02 | Cold start time on the live site | The audit environment can fetch the live page but cannot time it or reach its health address | Owner. Visit after 20 minutes of quiet and time the wait |
| B 03 | Response times and rate limiting on the live site | Same | Owner or a load testing service |
| B 04 | Exact commit deployed on Render | Render dashboard not reachable | Owner |
| B 05 | Safari and Firefox | Browsers not installed | Owner |
| B 06 | Hand entered reference charts | File is empty. Appears as the 1 skipped test | Owner, see K 02 |

## 3. Limits by design

These are deliberate and are stated to visitors.

1. Astrology is a traditional system of interpretation and is not scientifically established prediction. The validation in this repository concerns astronomy and arithmetic only.
2. The product declines questions about death, length of life, gemstones, remedies, mantras, lucky numbers and chart matching.
3. Nothing is stored. A visitor who clears their browser must enter their details again.
4. There are no accounts, so there is no saved history of questions.
5. The readings are generated by fixed rules. No AI model is involved at any point.

## 4. Review before going live

This branch has not been deployed. Before merging to `main`.

1. Read `REGRESSION_AUDIT.md` section 2 and confirm each fix is wanted.
2. Decide K 07.
3. Run the site locally and look at the new landing page on a phone.
4. Merge. Render deploys `main` automatically within about 10 minutes.
5. After deployment, confirm `/v1/health` reports `ok` and create one chart.
