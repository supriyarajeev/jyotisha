"""Privacy guards. Only the product is public. No user data leaves the machine or enters Git."""
import re
import subprocess
from datetime import date, time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from jyotisha.api import app
from jyotisha.birth import BirthInput, calculate_birth_identity

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "backend" / "jyotisha" / "web"
ALLOWED_HOSTS = {"github.com", "www.w3.org", "127.0.0.1"}


def test_frontend_talks_to_no_third_party():
    # No trackers or outside scripts in the page files. Fonts are served from this server, never from a font host.
    for f in WEB.iterdir():
        if not f.is_file():
            continue
        text = f.read_text()
        for host in re.findall(r"https?://([A-Za-z0-9.-]+)", text):
            assert host in ALLOWED_HOSTS, f"{f.name} references {host}"
        assert "sendBeacon" not in text and "XMLHttpRequest" not in text and "WebSocket" not in text
    js = (WEB / "app.js").read_text()
    assert set(re.findall(r'(?:api|post)\("(/[^"?]*)', js)) <= {"/v1/chart", "/v1/ask", "/v1/learn", "/v1/sources", "/v1/area", "/v1/areas", "/v1/period",
                                                              "/v1/locations/search", "/v1/conventions", "/v1/sample"}
    css = (WEB / "styles.css").read_text()
    assert set(re.findall(r"url\(([^)]*)\)", css)) <= {'"/static/fonts/source-serif-4-latin-wght-normal.woff2"', '"/static/fonts/source-serif-4-latin-ext-wght-normal.woff2"'}
    assert sorted(x.name for x in (WEB / "fonts").iterdir()) == ["OFL.txt", "source-serif-4-latin-ext-wght-normal.woff2", "source-serif-4-latin-wght-normal.woff2"]
    assert set(re.findall(r'fetch\("(/[^"?]*)', js)) <= {"/v1/report.pdf", "/v1/reports.zip", "/v1/health"}
    assert set(re.findall(r'fetchFile\("(/[^"?]*)', js)) == {"/v1/report.pdf", "/v1/reports.zip"}
    # Usage events are fixed names. Nothing built from the chart or the form can reach the counter.
    names = re.search(r"var EVENTS = \{(.*?)\};", js, re.S).group(1)
    assert set(re.findall(r'"([a-z0-9-]+)"', names)) == {"birth-chart-generated", "pdf-download-option-1", "pdf-download-option-2", "pdf-download-option-3",
                                                      "pdf-download-all-zip", "pdf-download-single-chart", "question-asked"}
    assert js.count("goatcounter.count(") == 2 and js.count("no_session: true") == 1
    assert "document.cookie" not in js


def test_browser_stores_inputs_only_under_one_key_and_can_delete_them():
    js = (WEB / "app.js").read_text()
    assert js.count("localStorage.setItem") == 1 and js.count("localStorage.removeItem") == 1
    assert "sessionStorage" not in js and "indexedDB" not in js


def _snapshot(folder: Path) -> dict:
    return {p: p.stat().st_mtime_ns for p in folder.rglob("*")
            if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts
            and ".pytest_cache" not in p.parts and ".venv" not in p.parts}


def test_calculating_a_chart_writes_nothing_to_the_project_folder():
    before = _snapshot(ROOT)
    calculate_birth_identity(BirthInput(date(1975, 6, 15), time(10, 20), 13.08784, 80.27847, "Chennai"))
    client = TestClient(app)
    client.post("/v1/birth-identity", json={"birth_date": "1975-06-15", "birth_time": "10:20:00",
                                           "latitude": 13.08784, "longitude": 80.27847, "place_name": "Chennai"})
    client.get("/v1/locations/search", params={"q": "Chennai", "prefix": "true"})
    body = {"birth_date": "1975-06-15", "birth_time": "10:20:00", "latitude": 13.08784, "longitude": 80.27847}
    client.post("/v1/chart", json=body)
    client.post("/v1/ask", json={**body, "question": "Tell me about my career and the next five years"})
    client.post("/v1/learn", json=body)
    client.post("/v1/area", json={**body, "area": "career"})
    client.post("/v1/areas", json=body)
    client.post("/v1/period", json={**body, "mahadasha": "Saturn"})
    assert client.post("/v1/reports.zip", json=body).status_code == 200
    for kind in ("kundali", "essential", "comprehensive"):
        assert client.post("/v1/report.pdf", params={"kind": kind}, json=body).status_code == 200
    assert client.post("/v1/report.pdf", json=body).status_code == 200
    assert _snapshot(ROOT) == before


def test_consultation_uses_no_ai_service_and_no_network_library():
    # Answers come from the rule engine. No model provider, key or HTTP client appears in the backend.
    for f in (ROOT / "backend" / "jyotisha").rglob("*.py"):
        text = f.read_text()
        for banned in ("import requests", "import httpx", "urllib.request", "anthropic", "openai", "http.client", "import socket"):
            assert banned not in text, f"{f.name} contains {banned}"


def test_gitignore_blocks_exports_and_secrets():
    rules = (ROOT / ".gitignore").read_text().split()
    for needed in (".env", "*.png", "*.jpg", "*.pdf", "*.xlsx", "*.csv", "*.sqlite", "*.db", "profiles/",
                   "backend/tests/golden/private_*.csv"):
        assert needed in rules, needed


def test_tracked_files_are_product_files_only():
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("Not a Git checkout")
    if not out.strip():
        pytest.skip("Not a Git checkout")
    allowed = {".py", ".md", ".json", ".sql", ".txt", ".se1", ".html", ".css", ".js", ".example", ".gitignore", ".dockerignore", ".yaml", ".woff2", ".ttf", ""}
    for name in out.split("\n"):
        if not name:
            continue
        p = Path(name)
        if name == "backend/tests/golden/reference_charts.csv":
            continue
        if name == "backend/jyotisha/data_places.tsv.gz":      # the one compressed file allowed. Public GeoNames city data, checked line for line by MEM 001
            continue
        assert (p.suffix or p.name if p.name.startswith(".") else p.suffix) in allowed or p.name in {"Dockerfile", "LICENSE"}, name


def test_public_deployment_guards():
    import jyotisha.api as api
    client = TestClient(app)
    for path in ("/", "/static/app.js", "/v1/health", "/v1/conventions"):
        h = client.get(path).headers
        assert "default-src 'self'" in h["content-security-policy"] and "script-src 'self'" in h["content-security-policy"]
        assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY" and h["referrer-policy"] == "no-referrer"
    body = {"birth_date": "1975-06-15", "birth_time": "10:20:00", "latitude": 13.08784, "longitude": 80.27847}
    assert client.post("/v1/chart", json=body).headers["cache-control"] == "no-store"       # personal results are never cached
    assert "access-control-allow-origin" not in client.get("/v1/conventions", headers={"Origin": "https://example.org"}).headers

    # Rate limiter. A fixed number of calls per minute per client, then 429.
    api._hits.clear()
    assert all(api._allow("a", 3, 100.0 + i) for i in range(3))
    assert not api._allow("a", 3, 103.0) and api._allow("b", 3, 103.0)
    assert api._allow("a", 3, 161.0)                                    # the window slides after 60 seconds
    saved = api.RATE_LIMIT_PER_MIN
    api.RATE_LIMIT_PER_MIN = 2
    api._hits.clear()
    try:
        codes = [client.post("/v1/chart", json=body).status_code for _ in range(4)]
        assert codes == [200, 200, 429, 429]
        r = client.post("/v1/chart", json=body)
        assert r.status_code == 429 and r.headers["retry-after"] == "60" and "wait a minute" in r.json()["detail"]["message"]
        assert client.get("/v1/health").status_code == 200              # health checks are never limited
    finally:
        api.RATE_LIMIT_PER_MIN = saved
        api._hits.clear()


def test_visit_counting_is_off_by_default_and_sends_fixed_names_only():
    from jyotisha.api import analytics_code, build_security_headers, render_index

    html = (WEB / "index.html").read_text()
    # Off. Nothing changes and no outside host is allowed.
    assert analytics_code(None) is None and analytics_code("") is None
    assert render_index(html, None) == html
    off = build_security_headers(None)["Content-Security-Policy"]
    assert "goatcounter" not in off and "zgo.at" not in off
    # A malformed code can never inject markup or another host.
    for bad in ('x"><script>', "a.b", "a/b", "evil.com/x", " ", "-abc"):
        assert analytics_code(bad) is None
    # On. Exactly one script, one counting host, nothing else opened up.
    code = analytics_code("MySite-1")
    assert code == "mysite-1"
    on = build_security_headers(code)["Content-Security-Policy"]
    assert "script-src 'self' https://gc.zgo.at;" in on
    assert "connect-src 'self' https://mysite-1.goatcounter.com;" in on
    assert "'unsafe-inline'" not in on.split("script-src")[1].split(";")[0]
    page = render_index(html, code)
    assert page.count("<script") == html.count("<script") + 1
    assert 'data-goatcounter="https://mysite-1.goatcounter.com/count"' in page
    # Every call passes a literal name or the screen name. No birth field, chart or question text.
    js = (WEB / "app.js").read_text()
    calls = re.findall(r"[^a-zA-Z]track\(([^;]*)\);", js)
    assert calls == ['"/" + view + (view === "app" ? "/" + state.tab : "")']          # page views send the screen name only
    events = re.findall(r"trackEvent\(([^)]*)\)", js)
    assert len(events) >= 5
    for c in events:                                                                    # every event is a fixed key or a key held in a variable set from fixed keys
        assert re.fullmatch(r'"[a-z]+"|key|eventKey \|\| "kundali"|r\.kind', c.strip()), c
