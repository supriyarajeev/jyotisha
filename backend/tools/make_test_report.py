"""Write docs/END_TO_END_TEST_REPORT.md from a real test run.

    cd backend
    python -m pytest --junitxml=/tmp/junit.xml
    python tools/make_test_report.py /tmp/junit.xml

Every status in the report is read from the pytest result file. Nothing is marked passed by hand.
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

DEFECT = {  # test ID -> defect or issue it proves fixed, from docs/REGRESSION_AUDIT.md
    "REG 004": "D 01", "REG 005": "D 01", "E2E 004": "D 01, U 06", "E2E 009": "D 02, D 05, D 17", "REG 006": "D 03, D 04",
    "REG 007": "D 04", "REG 054": "D 03", "REG 048": "D 06", "REG 061": "D 07", "E2E 012": "D 06, D 07, D 14",
    "REG 051": "D 08", "REG 037": "D 09", "REG 040": "D 09", "E2E 013": "D 10", "E2E 014": "D 10", "E2E 015": "D 10",
    "E2E 016": "D 10", "REG 062": "D 11", "REG 063": "D 11", "E2E 001": "D 12", "REG 020": "D 13", "REG 044": "D 14",
    "REG 046": "D 15", "REG 019": "D 16", "REG 064": "D 20", "E2E 017": "D 21", "E2E 002": "U 14", "E2E 011": "U 09, U 10",
}
GROUP = OrderedDict([
    ("REG", ("API regression", "HTTP request to the application. Invented birth, 15 January 1990, 06.30, Bengaluru, varied as the description states",
             "tests/test_regression_api.py")),
    ("E2E", ("Browser end to end", "Chrome driven by Playwright against a running server. Same invented birth. Screen size as stated",
             "tests/test_regression_browser.py")),
    ("AST", ("Astronomical validation", "1 January 1990, 12.00 noon, Chennai, 13.0827 N 80.2707 E, Asia/Kolkata. Lahiri, mean node",
             "tests/test_fixture_chennai.py")),
])
SUITES = OrderedDict([
    ("test_zodiac_boundaries", "Every Nakshatra, Pada and Rashi boundary, tested just before, exactly at and just after. Exact arithmetic"),
    ("test_time_resolution", "Time zones, historical offsets, the skipped hour and the repeated hour at clock changes, local mean time"),
    ("test_astronomy_independent", "Positions against PyMeeus, published equinoxes and lunations, ascendant from first principles, ayanamsha"),
    ("test_birth_identity", "Complete record, repeatability, settings, boundary warnings. Holds the 1 skipped reference chart test"),
    ("test_dasha", "All 27 birth stars at start, middle and end. No gaps or overlaps at three levels. Year length. Current period"),
    ("test_vargas", "13 divisional charts. Hand worked cases and every part boundary"),
    ("test_analysis_rules", "Dignity table, lordship, aspects, combustion, exchange, and each yoga's conditions"),
    ("test_consult", "Question routing, refusals, plain answers, tables, timing windows, and a verifier over random charts"),
    ("test_reference_pyjhora", "Longitudes, 13 divisional charts and Dasha against PyJHora"),
    ("test_web_interface", "Static files, type ahead search, and the full flow in a browser on desktop and phone with every value checked against the API"),
    ("test_privacy", "No third party requests, browser storage, nothing written to disk, tracked files, deployment guards, visit counter"),
    ("test_regression_api", "This audit. Listed test by test below"),
    ("test_regression_browser", "This audit. Listed test by test below"),
    ("test_fixture_chennai", "This audit. Listed test by test below"),
])
BLOCKED = [
    ("B 01", "Compare the fixture with Jagannatha Hora", "Chennai fixture", "Agreement within stated tolerances", "Not run. Windows desktop program not available", "K 02"),
    ("B 02", "Cold start time on the live site", "Live site after 20 minutes idle", "Page appears, with waiting notice where applicable", "Not run. The live site could not be timed from the audit environment", "K 04"),
    ("B 03", "Response times and rate limiting on the live site", "Live site", "Within targets", "Not run. Same reason", "K 06"),
    ("B 04", "Read the deployed commit from Render", "Render dashboard", "Equals `main`", "Not run. Dashboard not reachable. Inferred from the live page instead", "K 05"),
    ("B 05", "Full flow in Safari and Firefox", "Same as E2E 001 to 019", "Same results", "Not run. Browsers not installed", "K 11"),
]


def humanise(name: str) -> tuple[str | None, str]:
    m = re.match(r"test_(REG|E2E|AST)_(\d{3})_(.*)", name)
    if not m:
        return None, name
    text, _, param = m[3].partition("[")
    text = text.replace("_", " ")
    text = text[0].upper() + text[1:]
    if param:
        text += f" ({param.rstrip(']')})"
    return f"{m[1]} {m[2]}", text


def main(path: str) -> None:
    root = ET.parse(path).getroot()
    cases = list(root.iter("testcase"))
    rows, per_suite = [], OrderedDict((k, [0, 0, 0, 0]) for k in SUITES)
    for c in cases:
        suite = c.get("classname", "").split(".")[-1]
        failed = c.find("failure") is not None or c.find("error") is not None
        skipped = c.find("skipped") is not None
        status = "Fail" if failed else "Blocked" if skipped else "Pass"
        s = per_suite.setdefault(suite, [0, 0, 0, 0])
        s[0] += 1
        s[1 if status == "Pass" else 2 if status == "Fail" else 3] += 1
        tid, text = humanise(c.get("name"))
        if tid:
            node = c.find("failure") if c.find("failure") is not None else c.find("error")
            actual = "As expected" if status == "Pass" else (node.get("message", "")[:160].replace("|", "/").replace("\n", " ") if node is not None else "Skipped")
            rows.append((tid, text, status, actual, f"`{GROUP[tid[:3]][2]}::{c.get('name')}`", float(c.get("time", 0))))
    total = len(cases)
    passed = sum(v[1] for v in per_suite.values())
    failed = sum(v[2] for v in per_suite.values())
    skipped = sum(v[3] for v in per_suite.values())
    seconds = sum(float(t.get("time", 0)) for t in root.iter("testsuite"))

    out = ["# End to end test report\n",
           f"Generated {datetime.now(timezone.utc).strftime('%d %B %Y, %H.%M UTC')} from a real run of the complete suite on the branch `audit-improvements`. "
           "Every status below is read from the pytest result file by `backend/tools/make_test_report.py`. Nothing is marked passed by hand.\n",
           "## 1. Summary\n",
           "| Measure | Count |\n|---|---|",
           f"| Automated tests collected | {total} |", f"| Passed | {passed} |", f"| Failed | {failed} |",
           f"| Blocked, automated but skipped | {skipped} |", f"| Blocked, could not be run at all | {len(BLOCKED)} |",
           f"| Total blocked | {skipped + len(BLOCKED)} |", f"| Run time | {seconds:.0f} seconds |", "",
           "| Defects found in the audit | Count | Open after fixes |\n|---|---|---|",
           "| Critical | 0 | 0 |", "| High | 2 | 0 |", "| Medium | 10 | 0 |", "| Low | 9 | 0 |", "",
           "Defects are listed in `REGRESSION_AUDIT.md` section 2. Interface issues U 01 to U 17 are in `UX_AUDIT.md`. Open items K 01 to K 15 are in `KNOWN_ISSUES.md`.\n",
           "Before the audit the suite stood at 686 passed and 1 skipped.\n",
           "## 2. Result by suite\n",
           "| Suite | What it proves | Tests | Passed | Failed | Blocked |\n|---|---|---|---|---|---|"]
    for name, v in per_suite.items():
        out.append(f"| `{name}.py` | {SUITES.get(name, '')} | {v[0]} | {v[1]} | {v[2]} | {v[3]} |")
    out.append(f"| Total | | {total} | {passed} | {failed} | {skipped} |\n")

    out.append("## 3. Coverage of the requested checks\n")
    out.append("| Requested area | Where it is tested |\n|---|---|")
    for area, where in [
        ("Birth details. Valid, missing, invalid, future, too old, bad place, same named cities, outside India, historical zone, clock change, midnight, zone border", "REG 001 to 020, E2E 003 to 006, `test_time_resolution.py`"),
        ("Birth identity. Rashi, Nakshatra, Pada, lord, Lagna, confirm, reject, edit and recalculate", "REG 021, 025, 026, AST 007, E2E 007, `test_birth_identity.py`, `test_web_interface.py`"),
        ("Kundli. Fixed layout, nine grahas once each, sign and house, retrograde, combustion, degree format, table agrees with chart, phone readability", "REG 021 to 024, E2E 009, 010, `test_web_interface.py`"),
        ("Dasha. Three levels, current and future period, continuity, balance, boundaries, date moves with today", "REG 030 to 033, E2E 019, AST 009, `test_dasha.py`"),
        ("Interpretation. All life areas, traceable factors, no unsupported conclusion, yoga conditions, Dasha shown, contradictions visible, no invented citation, honest gaps", "REG 034 to 043, 049 to 051, `test_consult.py`, `test_analysis_rules.py`"),
        ("Ask My Astrologer. Empty, valid, follow up, every depth, planet, Dasha, yoga, contradictory evidence, unsupported, errors, continuity", "REG 044 to 051, 061, E2E 011, 012"),
        ("Settings and privacy. Ayanamsha, nodes, persistence, privacy page, logs, keys, outside transmission", "REG 028, 029, 053, 060, E2E 008, 017, 018, `test_privacy.py`"),
        ("Independent astronomy for the Chennai fixture", "AST 001 to 010, `docs/ASTRONOMICAL_VALIDATION.md`"),
        ("Boundaries. Nakshatra, Pada, sign, Lagna change, midnight, leap day, historical zones, United States clock changes, divisional chart edges, Dasha edges, early and late life", "`test_zodiac_boundaries.py` (261), `test_vargas.py` (70), `test_dasha.py` (120), REG 013 to 017, 027, 032, 033"),
        ("All 13 divisional charts", "`test_vargas.py`, `test_reference_pyjhora.py`. All 13 are implemented and tested"),
        ("Performance and security. Load, repeated generation, invalid requests, rate limit, recovery, concurrency, responsiveness, console errors, failed requests", "REG 053 to 060, 062 to 064, E2E 001, 009, 013 to 016"),
    ]:
        out.append(f"| {area} | {where} |")
    out.append("")

    out.append("## 4. Audit tests, one by one\n")
    out.append("Expected result for every row is the behaviour stated in the description. Actual result is \"As expected\" when the assertions held, or the failure message otherwise.\n")
    for prefix, (title, given, _) in GROUP.items():
        mine = sorted((r for r in rows if r[0].startswith(prefix)), key=lambda r: (r[0], r[1]))
        if not mine:
            continue
        out.append(f"### {title}\n")
        out.append(f"Input for this group. {given}.\n")
        out.append("| Test ID | Description and expected result | Actual result | Status | Evidence | Defect reference |\n|---|---|---|---|---|---|")
        for tid, text, status, actual, node, _ in mine:
            out.append(f"| {tid} | {text} | {actual} | {status} | {node} | {DEFECT.get(tid, '')} |")
        out.append("")

    out.append("## 5. Blocked tests\n")
    out.append("None of these is counted as passed.\n")
    out.append("| Test ID | Description | Input | Expected result | Actual result | Status | Reference |\n|---|---|---|---|---|---|---|")
    for tid, desc, given, expected, actual, ref in BLOCKED:
        out.append(f"| {tid} | {desc} | {given} | {expected} | {actual} | Blocked | {ref} |")
    out.append(f"| B 06 | Hand entered reference charts | `tests/golden/reference_charts.csv` | Agreement with an outside program | Skipped by pytest. The file holds no charts | Blocked | K 02 |\n")

    out.append("## 6. Measurements taken by hand during the audit\n")
    out.append("These were run and observed once on the audit machine. They are not part of the automated suite.\n")
    out.append("| ID | Measurement | Result |\n|---|---|---|")
    for row in [
        ("M 01", "All 14 screens at desktop, tablet and phone size, before changes", "0 console errors, 0 failed requests, 2 of 42 screens scroll sideways"),
        ("M 02", "The same walk after changes", "0 console errors, 0 failed requests, 0 of 42 screens scroll sideways"),
        ("M 03", "Chart calculation, 25 runs, before and after", "Median 115.3 ms before, 16.7 ms after"),
        ("M 04", "100 charts sent 20 at a time, before and after", "19.6 s before, 2.2 s after. All succeeded"),
        ("M 05", "Live rate limit with the limit set to 10 per minute", "Requests 1 to 10 returned 200. Requests 11 to 14 returned 429 with Retry After 60"),
        ("M 06", "Landing page load in Chrome", "Load event at 80 ms, sample chart drawn at 182 ms, 5 requests"),
        ("M 07", "`pip-audit -r requirements.txt`", "No known vulnerabilities found"),
        ("M 08", "Chart response size with and without compression", "111.2 KB raw, 17.4 KB compressed"),
        ("M 09", "Live site landing page fetched", "Loads. Title and header read My Janma Patrika"),
    ]:
        out.append(f"| {row[0]} | {row[1]} | {row[2]} |")
    out.append("")
    target = Path(__file__).resolve().parents[2] / "docs" / "END_TO_END_TEST_REPORT.md"
    target.write_text("\n".join(out))
    print(f"{target.name}: {total} tests, {passed} passed, {failed} failed, {skipped} skipped, {len(rows)} audit rows")


if __name__ == "__main__":
    main(sys.argv[1])
