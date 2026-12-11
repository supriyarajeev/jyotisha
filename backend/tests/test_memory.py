"""The service stays inside a small instance. Invented births only."""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from jyotisha import api, memory
from jyotisha.geocoding import OfflineGazetteer, _norm

ROOT = Path(__file__).resolve().parent.parent
BODY = {"birth_date": "1990-01-15", "birth_time": "06:30", "latitude": 12.9716, "longitude": 77.5946, "place_name": "Zzyzx Marker Town", "timezone_id": "Asia/Kolkata"}


def test_MEM_001_the_compact_place_list_is_the_same_data_as_the_package_it_was_built_from():
    import geonamescache
    cities = geonamescache.GeonamesCache().get_cities()
    g = OfflineGazetteer()
    assert len(g._entries) == len(cities) == json.loads((ROOT / "jyotisha" / "data_places.json").read_text())["cities"]
    by_id = {p.source_id: (name, alts, raw, p) for name, alts, raw, p in g._entries}
    for gid, c in cities.items():
        name, alts, raw, p = by_id[str(gid)]
        assert p.name == " ".join(c["name"].split()) and p.country_code == c["countrycode"] and p.timezone_id == c["timezone"]
        assert p.latitude == float(c["latitude"]) and p.longitude == float(c["longitude"]) and p.population == int(c.get("population", 0))
        want = {_norm(" ".join(a.split())) for a in c.get("alternatenames", ())} - {""}
        assert set(alts.strip("\x1f").split("\x1f")) - {""} == want, gid           # every other spelling is still searchable
        assert len(raw.split("\x1f")) == len(alts.strip("\x1f").split("\x1f"))     # and still shown as it was written
    assert (ROOT / "jyotisha" / "data_places.tsv.gz").stat().st_size < 6_000_000
    assert "geonamescache" not in (ROOT / "requirements.txt").read_text().split("# tests")[0]      # the running service does not need the package


def test_MEM_002_one_worker_and_a_few_requests_at_a_time_are_stated_outright():
    docker = (ROOT / "Dockerfile").read_text()
    assert "--workers 1" in docker and "MALLOC_ARENA_MAX=2" in docker
    assert memory.THREADS == 6 and memory.PDF_SLOTS == 2
    with TestClient(api.app) as client:                                           # entering the client runs the startup step
        import anyio.to_thread
        seen = []
        client.portal.call(lambda: seen.append(anyio.to_thread.current_default_thread_limiter().total_tokens))
        assert seen == [memory.THREADS]


def test_MEM_003_reports_are_built_a_few_at_a_time_and_a_full_queue_says_busy(monkeypatch):
    from jyotisha import report
    running, peak, lock = [0], [0], threading.Lock()
    real = report.build_pdf

    def slow(*a, **k):
        with lock:
            running[0] += 1; peak[0] = max(peak[0], running[0])
        time.sleep(0.25)
        try:
            return real(*a, **k)
        finally:
            with lock:
                running[0] -= 1
    monkeypatch.setattr(report, "build_pdf", slow)
    client = TestClient(api.app)
    codes = []
    ts = [threading.Thread(target=lambda: codes.append(client.post("/v1/report.pdf", params={"kind": "essential"}, json=BODY).status_code)) for _ in range(6)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert codes == [200] * 6 and peak[0] <= memory.PDF_SLOTS                     # all served, never more than two at once
    monkeypatch.setattr(memory, "PDF_WAIT", 0.05)
    held = [memory._pdf.acquire() for _ in range(memory.PDF_SLOTS)]
    try:
        r = client.post("/v1/report.pdf", params={"kind": "essential"}, json=BODY)
        assert r.status_code == 429 and r.json()["detail"]["error"] == "busy" and r.headers["retry-after"] == "30"
    finally:
        [memory._pdf.release() for _ in held]
    assert client.post("/v1/report.pdf", params={"kind": "kundali"}, json=BODY).status_code == 200      # slots are given back


def test_MEM_004_memory_log_lines_are_structured_and_carry_no_personal_detail(capsys):
    client = TestClient(api.app)
    client.get("/v1/locations/search", params={"q": "davangere", "prefix": "true"})
    client.post("/v1/chart", json=BODY)
    client.post("/v1/ask", json={**BODY, "question": "Will my secret marker question be logged?"})
    client.post("/v1/report.pdf", params={"kind": "comprehensive"}, json=BODY)
    lines = [json.loads(x) for x in capsys.readouterr().out.splitlines() if x.startswith('{"event"')]
    events = [x["event"] for x in lines]
    for needed in ("chart_start", "chart_end", "interpretation_start", "interpretation_end", "pdf_start", "pdf_end", "request_done"):
        assert needed in events, needed
    allowed = {"event", "rss_mb", "ms", "rss_before_mb", "route", "status", "kind", "version", "threads", "pdf_slots", "workers"}
    flat = json.dumps(lines).lower()
    for x in lines:
        assert set(x) <= allowed and isinstance(x["rss_mb"], int), x
    for private in ("1990", "06:30", "12.97", "77.59", "zzyzx", "bengaluru", "davangere", "secret marker", "asia/kolkata"):
        assert private not in flat, private
    assert {x["route"] for x in lines if x["event"] == "request_done"} == {"/v1/chart", "/v1/ask", "/v1/report.pdf"}      # the city search is not logged at all


def _serve(port):
    env = dict(os.environ, JYOTISHA_RATE_LIMIT_PER_MIN="100000", MALLOC_ARENA_MAX="2", JYOTISHA_MEMORY_LOG="0")
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "jyotisha.api:app", "--host", "127.0.0.1", "--port", str(port), "--workers", "1", "--no-access-log"],
                            cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def call(path, body=None, params=None):
        url = f"http://127.0.0.1:{port}" + path + ("?" + urllib.parse.urlencode(params) if params else "")
        req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers={"content-type": "application/json"} if body is not None else {})
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    for _ in range(100):
        try:
            call("/v1/health"); break
        except Exception:
            time.sleep(0.1)
    rss = lambda: int(open(f"/proc/{proc.pid}/statm").read().split()[1]) * os.sysconf("SC_PAGE_SIZE") // 2 ** 20
    return proc, call, rss


@pytest.mark.skipif(not os.path.exists("/proc/self/statm"), reason="memory can be read this way on Linux only")
def test_MEM_005_a_real_server_process_stays_far_below_the_limit_of_the_free_instance():
    proc, call, rss = _serve(8931)
    try:
        start = rss()
        call("/v1/locations/search", params={"q": "bangalore", "prefix": "true"})
        after_search = rss()
        call("/v1/chart", BODY); call("/v1/areas", BODY); call("/v1/ask", {**BODY, "question": "Give me my full reading"})
        for kind in ("kundali", "essential", "comprehensive"):
            assert call("/v1/report.pdf", BODY, {"kind": kind})[0] == 200
        warm = rss()
        codes = []
        ts = [threading.Thread(target=lambda: codes.append(call("/v1/report.pdf", BODY, {"kind": "comprehensive"})[0])) for _ in range(12)]
        [t.start() for t in ts]; [t.join() for t in ts]
        burst = rss()
        for _ in range(10):
            call("/v1/chart", BODY); call("/v1/report.pdf", BODY, {"kind": "comprehensive"})
        end = rss()
    finally:
        proc.terminate()
    assert codes == [200] * 12
    assert start < 90 and after_search - start < 80        # the place list was 134 MB before version 0.12.4
    assert warm < 220 and burst < 260 and end < 260        # the free instance allows 512 MB. Twelve reports at once used to reach about 330 MB and forty 636 MB
    assert end - burst < 15                                # and it does not keep growing
