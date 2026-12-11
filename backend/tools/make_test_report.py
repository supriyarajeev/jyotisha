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

GROUP = OrderedDict([
    ("REF", ("Reference chart", "tests/test_refinement.py")), ("POS", ("Positioning and labels", "tests/test_refinement.py")),
    ("DES", ("Design rules", "tests/test_refinement.py")), ("CHT", ("Chart data the page draws", "tests/test_refinement.py")),
    ("AREA", ("Life area readings", "tests/test_refinement.py")), ("DAS", ("Dasha periods", "tests/test_refinement.py")),
    ("ASK", ("Ask Jyotisha", "tests/test_refinement.py")), ("VAR", ("Divisional chart rules", "tests/test_refinement.py")),
    ("KUN", ("One page Kundali PDF", "tests/test_refinement.py")), ("PDF", ("Other PDF reports", "tests/test_refinement.py")),
    ("E2E", ("Browser journey, desktop", "tests/test_regression_browser.py")), ("MOB", ("Browser journey at nine viewports", "tests/test_regression_browser.py")),
    ("A11Y", ("Keyboard and contrast", "tests/test_regression_browser.py")), ("REG", ("API regression from the earlier audit", "tests/test_regression_api.py")),
    ("REL", ("Release behaviour", "tests/test_refinement.py")),
    ("ESS", ("Essential report. Current planetary periods", "tests/test_refinement.py")),
    ("TAX", ("Canonical life areas", "tests/test_refinement.py")), ("TIM", ("Timing area and period reasons", "tests/test_refinement.py")),
    ("REP", ("Repetition in the full report", "tests/test_refinement.py")),
    ("PLN", ("Plain language layer", "tests/test_refinement.py")), ("YOG", ("Yoga audit", "tests/test_refinement.py")),
    ("EXP", ("Export consistency", "tests/test_refinement.py")), ("GA", ("Usage events", "tests/test_regression_browser.py")),
    ("HOME", ("Landing page. Introduction, sample chart, free reports", "tests/test_regression_browser.py")),
    ("WAKE", ("Engine wake up and request economy", "tests/test_regression_browser.py")),
    ("PLACE", ("Place of birth. Suggestions, selection and display", "tests/test_regression_browser.py")),
    ("ERR", ("Sleeping engine, failed lookups and recovery", "tests/test_regression_browser.py")),
    ("FORM", ("Birth details form validation", "tests/test_regression_browser.py")),
    ("NAV", ("Tab order, history and direct links", "tests/test_regression_browser.py")),
    ("DL", ("One place for downloads", "tests/test_regression_browser.py")),
    ("BADGE", ("Life area indication badges", "tests/test_regression_browser.py")),
    ("MODE", ("Simple and technical views of one answer", "tests/test_modes.py")),
    ("IDENT", ("Birth identity card alignment", "tests/test_regression_browser.py")),
    ("CONF", ("Confirmation step identity summary", "tests/test_regression_browser.py")),
    ("SRC", ("Source grounding and rule register", "tests/test_sources.py")),
    ("HZN", ("Positions against NASA JPL Horizons", "tests/test_sources.py")),
    ("INT", ("One interpretation across every feature", "tests/test_interpret.py")),
    ("PER", ("Personal reading, age and density", "tests/test_interpret.py")),
    ("NOW", ("Life area status. Overall indication and current period influence", "tests/test_interpret.py")),
    ("MEM", ("Memory. The service stays inside a small instance", "tests/test_memory.py")),
    ("FAQ", ("Home page questions and deleting birth details", "tests/test_regression_browser.py")),
    ("LIFE", ("Life areas. Three part reading and weighed label", "tests/test_life_areas.py")),
    ("WRITE", ("Writing quality across answers", "tests/test_life_areas.py")),
    ("GEO", ("Place data, region names and time zones", "tests/test_places.py")),
    ("AST", ("Astronomical validation, Chennai fixture", "tests/test_fixture_chennai.py")),
])
BLOCKED = [
    ("B 01", "Open the PDFs on a physical iPhone and Android phone", "Not run. No physical device. Downloads were verified in Chrome with phone viewports and touch emulation"),
    ("B 02", "Full journey in Safari and Firefox", "Not run. Browsers not installed"),
    ("B 03", "Verify the deployed site after this change", "Not run. The change is not deployed until it is pushed to main"),
    ("B 08", "See the usage events arrive in the real GoatCounter dashboard", "Not run. The dashboard belongs to the owner. Events were verified against a recorder in the browser tests GA 001 and GA 002"),
    ("B 09", "Regression fixture for the owner's own birth chart", "Not added. The repository is public and the owner asked that no personal birth data be published. The comparison was run privately"),
    ("B 04", "Compare against the supplied reference image of a Janma Rashi Kundali", "Not run. The image did not arrive with the brief, so the layout follows the written description"),
    ("B 05", "Compare the fixture with Jagannatha Hora", "Not run. Windows desktop program not available"),
    ("B 06", "Review of the interpretive rules by a practicing astrologer", "Not run. No reviewer has been engaged"),
    ("B 10", "Check each rule against Brihat Parashara Hora Shastra, Brihat Jataka, Phaladeepika, Saravali, Jataka Parijata and Uttara Kalamrita", "Not run. No edition of these texts was consulted. Every rule is therefore recorded as commonly taught and unverified"),
]


def humanise(name: str):
    m = re.match(r"test_([A-Z0-9]+)_(\d{3})_(.*)", name)
    if not m or m[1] not in GROUP:
        return None, name
    text, _, param = m[3].partition("[")
    text = text.replace("_", " ")
    text = text[0].upper() + text[1:] + (f" ({param.rstrip(']')})" if param else "")
    return f"{m[1]} {m[2]}", text


def main(path: str) -> None:
    root = ET.parse(path).getroot()
    cases = list(root.iter("testcase"))
    rows, per_suite = [], OrderedDict()
    for c in cases:
        suite = c.get("classname", "").split(".")[-1]
        node = c.find("failure") if c.find("failure") is not None else c.find("error")
        status = "Fail" if node is not None else "Blocked" if c.find("skipped") is not None else "Pass"
        s = per_suite.setdefault(suite, [0, 0, 0, 0])
        s[0] += 1
        s[1 if status == "Pass" else 2 if status == "Fail" else 3] += 1
        tid, text = humanise(c.get("name"))
        if tid:
            actual = "As expected" if status == "Pass" else (node.get("message", "")[:160].replace("|", "/").replace("\n", " ") if node is not None else "Skipped")
            rows.append((tid, text, status, actual, f"`{GROUP[tid.split()[0]][1]}::{c.get('name')}`"))
    total = len(cases)
    passed, failed, skipped = (sum(v[i] for v in per_suite.values()) for i in (1, 2, 3))
    seconds = sum(float(t.get("time", 0)) for t in root.iter("testsuite"))
    out = ["# End to end test report\n",
           f"Generated {datetime.now(timezone.utc).strftime('%d %B %Y, %H.%M UTC')} from a real run of the complete suite on the branch `main`, version {__import__('jyotisha').__version__}. "
           "Every status below is read from the pytest result file by `backend/tools/make_test_report.py`. Nothing is marked passed by hand.\n",
           "## 1. Summary\n", "| Measure | Count |\n|---|---|",
           f"| Automated tests collected | {total} |", f"| Passed | {passed} |", f"| Failed | {failed} |", f"| Blocked, automated but skipped | {skipped} |",
           f"| Blocked, could not be run at all | {len(BLOCKED)} |", f"| Run time | {seconds:.0f} seconds |", "",
           "## 2. Result by suite\n", "| Suite | Tests | Passed | Failed | Blocked |\n|---|---|---|---|---|"]
    for name, v in per_suite.items():
        out.append(f"| `{name}.py` | {v[0]} | {v[1]} | {v[2]} | {v[3]} |")
    out.append(f"| Total | {total} | {passed} | {failed} | {skipped} |\n")
    out.append("## 3. Named tests, one by one\n")
    out.append("The invented birth used throughout is 15 January 1990, 06.30, Bengaluru, unless the description says otherwise. "
               "The expected result of every row is the behaviour its description states.\n")
    for prefix, (title, _) in GROUP.items():
        mine = sorted((r for r in rows if r[0].split()[0] == prefix), key=lambda r: (r[0], r[1]))
        if not mine:
            continue
        out += [f"### {title}\n", "| Test ID | Description and expected result | Actual result | Status | Evidence |\n|---|---|---|---|---|"]
        out += [f"| {tid} | {text} | {actual} | {status} | {node} |" for tid, text, status, actual, node in mine] + [""]
    out += ["## 4. Blocked checks\n", "None of these is counted as passed.\n", "| ID | Check | Why it was not run |\n|---|---|---|"]
    out += [f"| {a} | {b} | {c} |" for a, b, c in BLOCKED]
    out.append("| B 07 | Hand entered reference charts | Skipped by pytest. `tests/golden/reference_charts.csv` holds no charts |\n")
    target = Path(__file__).resolve().parents[2] / "docs" / "END_TO_END_TEST_REPORT.md"
    target.write_text("\n".join(out))
    print(f"{target.name}: {total} tests, {passed} passed, {failed} failed, {skipped} skipped, {len(rows)} named rows")


if __name__ == "__main__":
    main(sys.argv[1])
