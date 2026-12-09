"""Web interface. Static serving, type ahead search, and a real browser run.

The browser test drives Chrome through the whole flow and checks that every
value on screen equals the value the calculation API returned. It is skipped
when Playwright or a browser is not installed.
"""
import socket
import threading
import time as _time

import pytest
from fastapi.testclient import TestClient

from jyotisha.api import app
from jyotisha.geocoding import OfflineGazetteer

client = TestClient(app)

# Fixed sign layout of the South Indian chart, row and column from the top left.
EXPECTED_LAYOUT = {12: (1, 1), 1: (1, 2), 2: (1, 3), 3: (1, 4), 4: (2, 4), 5: (3, 4),
                   6: (4, 4), 7: (4, 3), 8: (4, 2), 9: (4, 1), 10: (3, 1), 11: (2, 1)}


def test_index_and_assets_are_served():
    r = client.get("/")
    assert r.status_code == 200 and "My Janma Patrika" in r.text and "Public Beta" in r.text
    for path in ("/static/app.js", "/static/styles.css"):
        assert client.get(path).status_code == 200
    assert client.get("/v1/health").json()["status"] == "ok"


def test_frontend_contains_no_calculation_or_secrets():
    js = client.get("/static/app.js").text
    for forbidden in ("Math.sin", "Math.cos", "Math.atan", "ayanamsa =", "api_key", "apikey", "secret", "password"):
        assert forbidden.lower() not in js.lower(), forbidden
    assert "innerHTML" not in js          # all text is inserted as text, never as markup


def test_conventions_lists_twelve_rashis_in_order():
    rashis = client.get("/v1/conventions").json()["rashis"]
    assert [r["number"] for r in rashis] == list(range(1, 13))
    assert rashis[0]["name"] == "Mesha" and rashis[11]["name"] == "Meena"


def test_prefix_search_for_type_ahead():
    g = OfflineGazetteer()
    assert g.search("Beng") == []                                   # exact mode unchanged
    names = [p.name for p in g.search("Beng", prefix=True, limit=10)]
    assert "Bengaluru" in names
    assert g.search("Mys", "IN", prefix=True)[0].name == "Mysuru"
    assert g.search("B", prefix=True) == []                         # one letter is too short
    top = g.search("Los Angeles", prefix=True)[0]
    assert top.country_name == "United States" and top.admin1 == "CA"
    r = client.get("/v1/locations/search", params={"q": "Chenn", "prefix": "true"})
    assert r.json()["candidates"][0]["name"] == "Chennai"
    assert client.get("/v1/locations/search", params={"q": "x" * 81}).status_code == 422


@pytest.fixture(scope="module")
def live_server():
    uvicorn = pytest.importorskip("uvicorn")
    sock = socket.socket(); sock.bind(("127.0.0.1", 0)); port = sock.getsockname()[1]; sock.close()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        _time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as pw:
        try:
            b = pw.chromium.launch(channel="chrome")
        except Exception:
            try:
                b = pw.chromium.launch()
            except Exception as exc:          # no browser installed on this machine
                pytest.skip(f"No browser available for the interface test ({exc.__class__.__name__})")
        yield b
        b.close()


def _fill_and_submit(page, date, hhmm, typed, pick):
    page.get_by_role("button", name="Create my birth chart").click()
    page.fill("#bdate", date)
    page.fill("#bplace", typed)
    page.locator(".suggestions button", has_text=pick).first.click()
    page.fill("#btime", hhmm)
    page.get_by_role("button", name="Calculate my chart").click()


def test_full_flow_matches_api_on_desktop_and_mobile(live_server, browser, tmp_path):
    api = client.post("/v1/birth-identity", json={
        "birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.97194, "longitude": 77.59369}).json()
    ident = api["birth_identity"]

    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(live_server)
    assert page.get_by_role("heading", name="Understand your chart. Explore your journey.").is_visible()
    assert page.locator("#main-nav").is_hidden()

    _fill_and_submit(page, "1990-01-15", "06:30", "Beng", "Bengaluru")
    page.get_by_role("heading", name="Does this look like you?").wait_for()
    tiles = page.locator(".identity .tile .v").all_inner_texts()
    assert tiles == [ident["janma_rashi"], ident["janma_nakshatra"], str(ident["nakshatra_pada"]),
                     ident["nakshatra_lord"], ident["lagna"]]
    assert "UTC+05:30" in page.inner_text("main")

    page.get_by_role("button", name="Confirm and generate my Kundli").click()
    page.get_by_role("heading", name="Welcome").wait_for()
    assert [b.inner_text() for b in page.locator("#main-nav button").all()] == \
        ["Dashboard", "My Kundli", "Planetary Positions", "Dasha", "Ask My Astrologer", "Learn Jyotisha", "Settings"]

    # The dashboard shows the running Dasha exactly as the engine computed it.
    full = client.post("/v1/chart", json={"birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.97194, "longitude": 77.59369}).json()
    run = full["running"]
    card = page.locator("#running-card").inner_text()
    assert run["mahadasha"]["lord"] in card and run["antardasha"]["lord"] in card and run["pratyantardasha"]["lord"] in card

    page.locator("#main-nav button", has_text="My Kundli").click()
    grid = page.locator(".kundli").first
    centre = grid.locator(".center").inner_text()
    assert "6.30 am" in centre and ident["janma_nakshatra"] in centre and "Lagna " + ident["lagna"] in centre
    assert "UTC+05:30" in centre and run["mahadasha"]["lord"] + " / " + run["antardasha"]["lord"] in centre
    box = grid.bounding_box()
    # Every sign box sits in its traditional position.
    for num, (row, col) in EXPECTED_LAYOUT.items():
        cb = grid.locator(f'.sign[data-rashi="{num}"]').bounding_box()
        assert round((cb["x"] - box["x"]) / (box["width"] / 4)) + 1 == col, num
        assert round((cb["y"] - box["y"]) / (box["height"] / 4)) + 1 == row, num
    # Every point sits in the sign the API calculated, and nowhere else.
    points = {"Lagna": api["lagna"], **api["grahas"]}
    for name, p in points.items():
        chips = grid.locator(f'.body-chip[data-point="{name}"]')
        assert chips.count() == 1, name
        cell = chips.locator("xpath=ancestor::div[contains(@class,'sign')]")
        assert cell.get_attribute("data-rashi") == str(p["rashi_number"]), name
    assert grid.locator(".sign.lagna").get_attribute("data-rashi") == str(api["lagna"]["rashi_number"])
    assert grid.locator(".sign.lagna").count() == 1

    # Every divisional chart places every point in the sign the engine calculated.
    for n, v in full["vargas"].items():
        page.locator(f'.chip[data-varga="{n}"]').click()
        g2 = page.locator(".kundli").first
        for name, sign in v["placements"].items():
            cell = g2.locator(f'.body-chip[data-point="{name}"]').locator("xpath=ancestor::div[contains(@class,'sign')]")
            assert cell.get_attribute("data-rashi") == str(sign), (n, name)
        assert g2.locator(".sign.lagna").get_attribute("data-rashi") == str(v["placements"]["Lagna"])
    assert "reliable" in page.inner_text("main")                      # D60 birth time warning is showing
    page.locator('.chip[data-varga="1"]').click()
    grid = page.locator(".kundli").first

    grid.locator('.body-chip[data-point="Saturn"]').click()
    detail = page.locator(".detail-panel").inner_text()
    sat = api["grahas"]["Saturn"]
    assert sat["degrees_in_rashi_dms"] in detail and sat["nakshatra"] in detail and sat["rashi"] in detail

    page.locator("#main-nav button", has_text="Planetary Positions").click()
    rows = page.locator("table.planets tbody tr")
    assert rows.count() == 10
    for i, (name, p) in enumerate(points.items()):
        cells = rows.nth(i).locator("td").all_inner_texts()
        assert cells[:7] == [name, p["rashi"], p["degrees_in_rashi_dms"], p["nakshatra"], str(p["pada"]),
                             p["nakshatra_lord"], str(p["house"])], name
    assert rows.nth(1).locator("td").all_inner_texts()[8] == full["analysis"]["planets"]["Sun"]["dignity"]["status"]
    page.screenshot(path=str(tmp_path / "desktop_planets.png"), full_page=True)

    # Dasha tab. Nine Mahadashas at most, the running one open, dates from the engine.
    page.get_by_role("button", name="Dasha", exact=True).click()
    assert page.locator(".dasha-md").count() == sum(1 for m in full["dasha"]["mahadashas"] if m["end"] > full["dasha"]["birth"])
    open_md = page.locator(".dasha-md[open]")
    assert open_md.count() == 1 and open_md.get_attribute("data-lord") == run["mahadasha"]["lord"]
    assert page.locator("#outlook-table tbody tr").count() == len(full["upcoming"])
    assert full["dasha"]["birth_nakshatra"] in page.inner_text("main")
    open_md.locator(".dasha-ad").first.locator("summary").click()
    open_md.locator(".dasha-ad").first.locator(".dasha-pd").first.wait_for()
    assert open_md.locator(".dasha-ad").first.locator(".dasha-pd").count() == 9
    page.screenshot(path=str(tmp_path / "desktop_dasha.png"), full_page=True)

    # Ask My Astrologer. The answer on screen is the engine's answer, word for word.
    page.get_by_role("button", name="Ask My Astrologer", exact=True).click()
    page.fill("#chat-input", "Tell me about my career")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".msg.bot .direct").first.wait_for()
    api_answer = client.post("/v1/ask", json={"birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.97194,
                                             "longitude": 77.59369, "question": "Tell me about my career"}).json()
    assert page.locator(".msg.bot .direct").first.inner_text() == api_answer["direct_answer"]
    assert api_answer["rating"] in page.locator(".msg.bot").first.inner_text()
    assert page.locator(".msg.bot").first.locator(".plain-block").count() == len(api_answer["plain_answer"])
    assert page.locator(".msg.bot details").count() == 0 and page.locator("#chat-depth").count() == 0   # clean, no expanders
    page.locator(".chip", has_text="What argues against this?").click()
    page.locator(".msg.bot").nth(1).wait_for()
    assert "what could work against it" in page.locator(".msg.bot").nth(1).inner_text().lower()
    page.fill("#chat-input", "when is the marriage window, age and what type of wife")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".msg.bot").nth(2).wait_for()
    third = page.locator(".msg.bot").nth(2)
    assert "when, and at what age" in third.inner_text().lower() and "what kind of partner" in third.inner_text().lower()
    m = client.post("/v1/ask", json={"birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.97194, "longitude": 77.59369,
                                     "question": "when is the marriage window, age and what type of wife", "context_topic": "career"}).json()
    assert third.locator("table.windows tbody tr").count() == len(m["windows"]) > 0
    page.fill("#chat-input", "when will I die")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".msg.bot").nth(3).wait_for()
    assert "do not predict death" in page.locator(".msg.bot").nth(3).inner_text()
    page.screenshot(path=str(tmp_path / "desktop_ask.png"), full_page=True)

    page.fill("#chat-input", "Give me my full reading")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".msg.bot").nth(4).wait_for()
    full_text = page.locator(".msg.bot").nth(4).inner_text().lower()
    for heading in ("you at a glance", "health and vitality", "wealth and finances", "career and profession", "love and relationships",
                    "marriage, husband or wife", "struggles and resilience", "special combinations in your chart (yogas)",
                    "planetary positions", "main periods (mahadasha)", "sub periods (antardasha)"):
        assert heading in full_text, heading
    assert "your strongest planets" not in full_text and "planets that need care" not in full_text
    reading = page.locator(".msg.bot").nth(4)
    assert reading.locator("table.data").count() == 3 and reading.locator("table.data").first.locator("tbody tr").count() == 10
    assert reading.locator("table.data").nth(1).locator(".pill", has_text="Now").count() == 1
    assert page.locator(".msg.bot details").count() == 0

    # Download the Kundli. A real PDF arrives as a file download.
    page.get_by_role("button", name="Dashboard", exact=True).click()
    with page.expect_download() as dl:
        page.locator('[data-action="download-kundli"]').first.click()
    assert dl.value.suggested_filename == "my-janma-patrika.pdf"
    saved = tmp_path / "kundli.pdf"
    dl.value.save_as(str(saved))
    assert saved.read_bytes()[:5] == b"%PDF-" and saved.stat().st_size > 8000

    # Privacy page is reachable from the footer.
    page.locator("#privacy-link").click()
    assert "No advertising, no tracking" in page.inner_text("main") and "keeps nothing" in page.inner_text("main")
    page.get_by_role("button", name="Back").click()

    # Learn Jyotisha. Eleven lessons, each tied to this chart.
    page.get_by_role("button", name="Learn Jyotisha", exact=True).click()
    page.locator(".lesson").first.wait_for()
    assert page.locator(".lesson").count() == 11 and "Dhanu" in page.locator(".lesson").first.inner_text()

    # Settings change goes through the engine and changes the fingerprint.
    page.locator("#main-nav button", has_text="Settings").click()
    before = page.locator("text=Calculation fingerprint").inner_text()
    page.select_option("#set-ayan", "raman")
    page.wait_for_function("t => !document.body.innerText.includes(t)", arg=before)
    page.select_option("#set-ayan", "lahiri")
    page.wait_for_function("t => document.body.innerText.includes(t)", arg=before)

    # A reload restores the profile by recalculating, and lands on the dashboard.
    page.reload()
    page.get_by_role("heading", name="Welcome").wait_for()
    assert page.locator(".identity .tile .v").all_inner_texts()[1] == ident["janma_nakshatra"]

    # Mobile. No horizontal overflow on any screen, tap targets large enough.
    page.set_viewport_size({"width": 375, "height": 740})
    for tab in ("Dashboard", "My Kundli", "Planetary Positions", "Dasha", "Ask My Astrologer", "Learn Jyotisha", "Settings"):
        page.get_by_role("button", name=tab, exact=True).click()
        page.wait_for_timeout(100)
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), tab
        for b in page.locator("button.btn, #main-nav button").all():
            if b.is_visible():
                assert b.bounding_box()["height"] >= 40
        page.screenshot(path=str(tmp_path / f"mobile_{tab.split()[-1].lower()}.png"), full_page=True)
    page.set_viewport_size({"width": 768, "height": 1024})
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

    # Delete removes the stored details.
    page.get_by_role("button", name="Delete my birth details").click()
    page.get_by_role("heading", name="Understand your chart. Explore your journey.").wait_for()
    assert page.evaluate("window.localStorage.getItem('jyotisha.profile.v1')") is None
    assert errors == []
    ctx.close()


def test_repeated_hour_asks_the_user_and_errors_show_no_results(live_server, browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 800})
    page = ctx.new_page()
    page.goto(live_server)
    _fill_and_submit(page, "2021-11-07", "01:30", "Los Ang", "Los Angeles, CA")
    page.get_by_text("This time happened twice that day").wait_for()
    assert page.locator(".identity").count() == 0
    page.get_by_role("button", name="The second time").click()
    page.get_by_role("heading", name="Does this look like you?").wait_for()
    assert "UTC-08:00" in page.inner_text("main")

    # A time that never existed shows a clear error and no chart.
    page.get_by_role("button", name="Something is incorrect").click()
    page.fill("#bdate", "2021-03-14"); page.dispatch_event("#bdate", "change")
    page.fill("#btime", "02:30"); page.dispatch_event("#btime", "change")
    page.get_by_role("button", name="Calculate my chart").click()
    alert = page.locator(".notice.error")
    alert.wait_for()
    assert "did not exist" in alert.inner_text() and "Nothing was calculated" in alert.inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    ctx.close()
