"""The whole journey in a real browser, on phone, tablet and desktop. Each test carries the ID used in
docs/END_TO_END_TEST_REPORT.md. Skipped when Playwright or a browser is not installed. The birth used is invented.
"""
import json
from io import BytesIO

import pytest
from fastapi.testclient import TestClient

from jyotisha.api import app

client = TestClient(app)
BODY = {"birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.9716, "longitude": 77.5946, "place_name": "Bengaluru, India"}
SIZES = {"w320": (320, 640), "w360": (360, 740), "w375": (375, 667), "w390": (390, 800), "w414": (414, 896), "w430": (430, 932),
         "landscape": (844, 390), "tablet": (820, 1100), "desktop": (1366, 850)}
TABS = [("dashboard", "Overview"), ("kundli", "Birth Chart"), ("planets", "Planets"), ("dasha", "Dasha"), ("areas", "Life Areas"),
        ("ask", "Ask Jyotisha"), ("learn", "Learn"), ("settings", "Settings")]
STORE = "jyotisha.profile.v1"
NO_SIDEWAYS = "document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"


def _page(browser, size="desktop"):
    w, h = SIZES[size]
    ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=w < 900, is_mobile=w < 900, accept_downloads=True)
    page = ctx.new_page()
    page.errors = []
    page.on("console", lambda m: page.errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    return ctx, page


def _fill(page, date="1990-01-15", hhmm="06:30", typed="Bengal", pick="Bengaluru"):
    page.get_by_role("button", name="Create my birth chart").first.click()
    if date:
        page.fill("#bdate", date)
    if typed:
        page.fill("#bplace", typed)
        page.locator(".suggestions button", has_text=pick).first.click()
    if hhmm:
        page.fill("#btime", hhmm)


def _open(page, base, **kw):
    page.goto(base)
    _fill(page, **kw)
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    page.get_by_role("button", name="These are correct. Open my chart").click()
    page.locator("#area-grid").wait_for()


def _tab(page, key):
    page.locator(f'#main-nav [data-tab="{key}"]').click()
    page.wait_for_timeout(250)


def _until(page, fn, tries=60):
    """Poll from Python. The page forbids evaluated strings, so wait_for_function cannot be used."""
    for _ in range(tries):
        try:
            if fn():
                return True
        except Exception:
            pass
        page.wait_for_timeout(120)
    raise AssertionError("condition was not met in time")


def _pdf_pages(path):
    from pypdf import PdfReader
    reader = PdfReader(path)
    return reader, [" ".join((p.extract_text() or "").split()) for p in reader.pages]


@pytest.fixture(scope="module")
def chart():
    return client.post("/v1/chart", json=BODY).json()


def test_E2E_001_landing_states_the_product_and_shows_a_calculated_sample(live_server, browser):
    ctx, page = _page(browser)
    page.goto(live_server)
    assert page.get_by_role("heading", name="Your Vedic birth chart, understood in depth.").is_visible()
    assert page.get_by_role("button", name="Create my birth chart").count() >= 2
    page.locator("#sample-chart .kundli").wait_for()
    sample = client.get("/v1/sample").json()
    lagna = sample["vargas"]["1"]["placements"]["Lagna"]
    assert page.locator(f'#sample-chart .sign[data-rashi="{lagna}"]').get_attribute("class").split().count("lagna") == 1
    body = page.locator("body").inner_text()
    for banned in ("South Indian", "Beta", "beta", "Ask My Astrologer", "prototype", "experimental", "AI"):
        assert banned not in body.split() and f" {banned} " not in body, banned
    credit = page.locator("p.credit")
    assert credit.inner_text() == "Developed by Supriya Rajeev"
    style = credit.evaluate("e => { const s = getComputedStyle(e); return [s.fontWeight, parseFloat(s.fontSize), s.backgroundColor] }")
    assert style[0] == "400" and style[1] <= 13.5 and style[2] in ("rgba(0, 0, 0, 0)", "transparent")
    assert page.evaluate("getComputedStyle(document.body).fontSize") == "16px"
    assert page.errors == []
    ctx.close()


def test_E2E_002_form_keeps_entries_and_explains_what_is_missing(live_server, browser):
    ctx, page = _page(browser, "w390")
    page.goto(live_server)
    page.get_by_role("button", name="Create my birth chart").first.click()
    for field in ("bdate", "btime", "bplace"):
        assert page.locator(f'label[for="{field}"]').count() == 1
        assert page.locator(f"#{field}").evaluate("e => e.getBoundingClientRect().height") >= 44
    page.fill("#bplace", "Springf")
    page.locator(".suggestions button").first.wait_for()
    assert page.locator(".suggestions button").count() >= 2                              # an ambiguous name offers a choice, never a guess
    assert page.locator(".suggestions button").first.evaluate("e => e.getBoundingClientRect().height") >= 44
    page.fill("#bplace", "Bengal")
    page.locator(".suggestions button", has_text="Bengaluru").first.click()
    page.fill("#bdate", "1990-01-15")
    page.get_by_role("button", name="Calculate my chart").click()
    alert = page.locator('.notice.error[role="alert"]')
    alert.wait_for()
    assert "time" in alert.inner_text().lower()
    assert page.input_value("#bdate") == "1990-01-15" and "Bengaluru" in page.locator(".chosen-place").inner_text()    # nothing entered is lost
    assert page.locator("#area-grid").count() == 0
    ctx.close()


def test_E2E_003_birth_identity_matches_the_engine_and_can_be_corrected(live_server, browser, chart):
    ctx, page = _page(browser)
    page.goto(live_server)
    _fill(page)
    page.check("#buncertain")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    text = page.locator("#app").inner_text()
    b = chart["record"]["birth_identity"]
    for needed in (b["janma_rashi"], b["janma_nakshatra"], b["nakshatra_lord"], b["lagna"], "26°08", "January 15, 1990", "Bengaluru", "Asia/Kolkata"):
        assert needed in text, needed
    sens = page.locator("#time-sensitivity").inner_text()
    assert "5 minutes" in sens and "navamsa lagna" in sens.lower() and "uncertain" in sens
    page.get_by_role("button", name="Something is incorrect. Edit my birth details").click()
    assert page.input_value("#bdate") == "1990-01-15" and page.input_value("#btime") == "06:30"
    page.fill("#btime", "18:30")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    other = client.post("/v1/chart", json={**BODY, "birth_time": "18:30:00"}).json()["record"]["birth_identity"]
    assert other["lagna"] != b["lagna"] and other["lagna"] in page.locator("#app").inner_text()
    ctx.close()


def test_E2E_004_rasi_chart_draws_every_placement_from_the_api(live_server, browser, chart):
    ctx, page = _page(browser)
    _open(page, live_server)
    _tab(page, "kundli")
    assert page.locator("#main-chart .kundli").get_attribute("data-varga") == "1"
    assert "birth chart · d1" in page.locator("#main-chart .center").inner_text().lower() and "Rāśi" in page.locator("#main-chart .center").inner_text()
    place, houses = chart["vargas"]["1"]["placements"], {int(k): v for k, v in chart["vargas"]["1"]["house_of_sign"].items()}
    layout = {12: (1, 1), 1: (1, 2), 2: (1, 3), 3: (1, 4), 4: (2, 4), 5: (3, 4), 6: (4, 4), 7: (4, 3), 8: (4, 2), 9: (4, 1), 10: (3, 1), 11: (2, 1)}
    for sign, (row, col) in layout.items():
        cell = page.locator(f'#main-chart .sign[data-rashi="{sign}"]')
        style = cell.get_attribute("style").replace(" ", "")
        assert f"grid-row:{row}" in style and f"grid-column:{col}" in style
        assert cell.locator(".hnum").inner_text() == str(houses[sign])
        assert sorted(cell.locator("[data-point]").evaluate_all("els => els.map(e => e.dataset.point)")) == sorted(p for p, s in place.items() if s == sign)
    assert page.locator("#main-chart .sign.lagna").count() == 1
    assert page.locator('#main-chart [data-point="Jupiter"] sup').inner_text() == "R"
    assert page.locator('#main-chart [data-point="Moon"] .deg').inner_text() == "18°01′"
    ctx.close()


def test_E2E_005_planet_panel_and_every_divisional_chart(live_server, browser, chart):
    ctx, page = _page(browser)
    _open(page, live_server)
    _tab(page, "kundli")
    page.locator('#main-chart [data-point="Saturn"]').click()
    panel = page.locator("#profile").inner_text()
    for needed in ("Śani", "Saturn", "Dhanu", "Purva Ashadha", "Dignity", "Aspects", "Rules"):
        assert needed in panel, needed
    assert page.locator('#main-chart [data-point="Saturn"]').get_attribute("aria-pressed") == "true"
    assert page.locator("[data-varga]").evaluate_all("els => [...new Set(els.filter(e => e.tagName === 'BUTTON').map(e => +e.dataset.varga))].sort((a, b) => a - b)") == [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 30, 60]
    for n in (9, 10, 60):
        page.locator(f'button[data-varga="{n}"]').click()
        page.wait_for_timeout(150)
        v = chart["vargas"][str(n)]
        assert page.locator("#main-chart .kundli").get_attribute("data-varga") == str(n)
        assert f"divisional chart · d{n}" in page.locator("#main-chart .center").inner_text().lower()
        assert "is a divisional chart" in page.locator("#varga-banner").inner_text()
        for point, sign in v["placements"].items():
            assert page.locator(f'#main-chart .sign[data-rashi="{sign}"] [data-point="{point}"]').count() == 1, (n, point)
        assert page.locator("#main-chart .deg").count() == 0                              # birth chart degrees never appear in a divisional chart
    assert "minutes" in page.locator("#varga-info").inner_text()                           # D60 states its birth time limit
    page.locator("#varga-banner button").click()
    assert page.locator("#main-chart .kundli").get_attribute("data-varga") == "1"
    assert page.errors == []
    ctx.close()


def test_E2E_006_planets_table_matches_the_api(live_server, browser, chart):
    ctx, page = _page(browser)
    _open(page, live_server)
    _tab(page, "planets")
    text = page.locator("#app").inner_text()
    for name, g in chart["record"]["grahas"].items():
        assert name in text and g["nakshatra"] in text and g["degrees_in_rashi_dms"] in text, name
    ctx.close()


def test_E2E_007_dasha_current_period_and_any_selected_period(live_server, browser, chart):
    ctx, page = _page(browser)
    _open(page, live_server)
    _tab(page, "dasha")
    run = chart["running"]
    now = page.locator("#now-card").inner_text()
    assert run["mahadasha"]["lord"] in now and run["antardasha"]["lord"] in now and run["pratyantardasha"]["lord"] in now
    assert page.locator(".timeline .seg").count() == 9 and page.locator(".timeline .seg.current").get_attribute("data-lord") == run["mahadasha"]["lord"]
    page.locator("#period-card .msg-head").wait_for()
    page.locator('.timeline .seg[data-lord="Jupiter"]').click()
    page.locator('#ad-card tr[data-ad="Saturn"]').click()
    _until(page, lambda: "Jupiter Mahadasha, Saturn Antardasha" in page.locator("#period-card").inner_text())
    card = page.locator("#period-card").inner_text()
    assert "how the two lords relate" in card.lower() and "Ahead" in card
    page.locator('.timeline .seg[data-lord="Sun"]').click()
    _until(page, lambda: "Sun Mahadasha" in page.locator("#period-card").inner_text())
    assert "Past" in page.locator("#period-card").inner_text()
    assert page.errors == []
    ctx.close()


def test_E2E_008_sixteen_life_areas_open_chart_specific_readings(live_server, browser):
    ctx, page = _page(browser)
    _open(page, live_server)
    _tab(page, "areas")
    assert page.locator("#area-grid [data-area]").count() == 16
    for key in ("career", "marriage", "spirituality"):
        page.locator(f'#area-grid [data-area="{key}"]').click()
        want = client.post("/v1/area", json={**BODY, "area": key}).json()
        _until(page, lambda: want["direct_answer"] in page.locator("#area-reading").inner_text())
        reading = page.locator("#area-reading").inner_text()
        assert want["direct_answer"] in reading, key
        for block in want["plain_answer"]:
            assert block["heading"].lower() in reading.lower(), (key, block["heading"])
        assert page.locator("#area-reading table").count() >= 2 and "what the chart cannot tell you" in reading.lower()
    page.locator('[data-action="explain"]').click()
    page.locator(".msg.bot .direct").wait_for()
    assert page.locator('#main-nav [data-tab="ask"]').get_attribute("aria-current") in ("page", "true") or "Ask Jyotisha" in page.locator("#app").inner_text()
    ctx.close()


def test_E2E_009_ask_jyotisha_answers_from_the_chart_and_keeps_context(live_server, browser):
    ctx, page = _page(browser)
    _open(page, live_server)
    _tab(page, "ask")
    assert page.get_by_role("heading", name="Ask Jyotisha").count() >= 1

    def ask(q):
        n = page.locator(".msg.bot").count()
        page.fill("#chat-input", q)
        page.get_by_role("button", name="Ask", exact=True).click()
        _until(page, lambda: page.locator(".msg.bot").nth(n).locator(".direct, .notice").count() > 0)
        return page.locator(".msg.bot").nth(n).inner_text()

    assert "Your 10th house is Kanya, ruled by Mercury" in ask("Tell me about my 10th house")
    assert "Navamsa Lagna is Vrishchika" in ask("Does my Navamsa support my birth chart?")
    assert "Rahu Mahadasha" in ask("What is my current Mahadasha?")
    saturn = ask("Why is Saturn important in my chart?")
    assert "Saturn" in saturn and "Dhanu" in saturn
    follow = ask("Why does it matter?")                                                   # no planet named. The last subject carries over
    assert "Saturn" in follow
    assert "Name the planet" not in follow
    assert page.errors == []
    ctx.close()


def test_E2E_010_settings_recalculate_and_birth_details_can_be_deleted(live_server, browser):
    ctx, page = _page(browser)
    _open(page, live_server)
    stored = json.loads(page.evaluate(f"localStorage.getItem('{STORE}')"))
    assert set(stored) <= {"form", "config", "place", "version", "saved_at", "body"} or "1990-01-15" in json.dumps(stored)
    assert "grahas" not in json.dumps(stored) and "mahadashas" not in json.dumps(stored)   # inputs only, never results
    _tab(page, "settings")
    before = page.locator("#conventions").inner_text()
    page.select_option("#set-node", "true")
    _until(page, lambda: page.locator("#conventions").inner_text() != before)
    assert "true" in page.locator("#conventions").inner_text().lower()
    page.get_by_role("button", name="Delete my birth details").click()
    page.get_by_role("heading", name="Your Vedic birth chart, understood in depth.").wait_for()
    assert page.evaluate(f"localStorage.getItem('{STORE}')") is None
    ctx.close()


def test_E2E_011_saved_details_reopen_the_chart_after_a_reload(live_server, browser):
    ctx, page = _page(browser, "w390")
    _open(page, live_server)
    page.reload()
    page.locator("#area-grid, #sample-chart").first.wait_for()
    if page.locator("#area-grid").count() == 0:
        page.get_by_role("button", name="Open my saved chart").first.click()
        page.locator("#area-grid").wait_for()
    assert "Purva Phalguni" in page.locator("#identity-card").inner_text()
    ctx.close()


def test_E2E_012_methodology_and_privacy_pages(live_server, browser):
    ctx, page = _page(browser)
    page.goto(live_server)
    page.locator("#method-link").click()
    text = page.locator("#app").inner_text()
    for needed in ("Parashari", "Lahiri", "Swiss Ephemeris", "Whole sign", "Vimshottari", "Mean"):
        assert needed.lower() in text.lower(), needed
    for wrong in ("Jaimini rules are used", "certified astrologer", "scientifically proven", "guaranteed"):
        assert wrong.lower() not in text.lower().replace("never a guaranteed", "").replace("not guaranteed", ""), wrong
    page.locator("#privacy-link").click()
    privacy = page.locator("#app").inner_text().lower()
    assert "this browser" in privacy or "your browser" in privacy
    ctx.close()


def test_E2E_013_kundali_pdf_downloads_and_agrees_with_the_screen(live_server, browser, chart, tmp_path):
    ctx, page = _page(browser)
    _open(page, live_server)
    _tab(page, "kundli")
    page.select_option("#paper-size", "a4")
    with page.expect_download() as d:
        page.locator('#downloads-card [data-action="download-kundli"]').click()
    path = tmp_path / d.value.suggested_filename
    d.value.save_as(path)
    assert d.value.suggested_filename == "my-janma-kundali.pdf"
    page.get_by_text("Saved to your Downloads folder").wait_for()                          # a visible confirmation
    reader, pages = _pdf_pages(path)
    assert len(pages) == 1 and round(float(reader.pages[0].mediabox.width)) == 842 and reader.pages[0].mediabox.width > reader.pages[0].mediabox.height
    for name, g in chart["record"]["grahas"].items():
        assert f"{g['rashi']} {g['degrees_in_rashi_dms'].split(chr(39))[0]}′ {g['nakshatra']} ({g['pada']})" in pages[0], name
    _tab(page, "dasha")
    assert chart["running"]["antardasha"]["lord"] in page.locator("#now-card").inner_text() and "CURRENT ANTARDASHA" in pages[0]
    ctx.close()


def test_E2E_014_full_report_and_single_chart_downloads(live_server, browser, tmp_path):
    ctx, page = _page(browser)
    _open(page, live_server)
    _tab(page, "kundli")
    with page.expect_download() as d:
        page.locator('[data-action="download-full"]').click()
    full = tmp_path / "full.pdf"
    d.value.save_as(full)
    _, pages = _pdf_pages(full)
    assert d.value.suggested_filename == "my-janma-patrika-full-report.pdf" and len(pages) >= 12 and "D60 Shashtiamsa" in " ".join(pages).replace("  ", " ")
    page.locator('button[data-varga="10"]').click()
    with page.expect_download() as d:
        page.locator('[data-action="download-chart"]').click()
    one = tmp_path / "one.pdf"
    d.value.save_as(one)
    _, pages = _pdf_pages(one)
    assert d.value.suggested_filename == "my-janma-patrika-d10.pdf" and len(pages) == 1 and "Dasamsa chart" in pages[0]
    with page.expect_download() as d:
        page.locator('[data-action="download-essential"]').click()
    assert d.value.suggested_filename == "my-janma-patrika-essential.pdf"
    assert page.locator('[data-action="print"]').count() == 1
    ctx.close()


@pytest.mark.parametrize("size", list(SIZES))
def test_MOB_001_whole_journey_at_each_viewport(live_server, browser, size, tmp_path):
    ctx, page = _page(browser, size)
    _open(page, live_server)
    seen = []

    def check(tag):
        page.wait_for_timeout(200)
        assert page.evaluate(NO_SIDEWAYS), f"{size} {tag} scrolls sideways"
        seen.append(tag)

    check("overview")
    assert [(b.get_attribute("data-tab"), b.inner_text().strip()) for b in page.locator("#main-nav [data-tab]").all()] == TABS
    _tab(page, "kundli"); check("chart")
    box = page.locator("#main-chart .kundli").bounding_box()
    assert box["width"] <= SIZES[size][0] and abs(box["width"] - box["height"]) < 3
    spill = page.evaluate("""() => [...document.querySelectorAll('#main-chart .sign')].filter(s => [...s.querySelectorAll('[data-point]')].some(b => {
        const r = b.getBoundingClientRect(), c = s.getBoundingClientRect(); return r.bottom > c.bottom + 1 || r.right > c.right + 1 || r.left < c.left - 1; })).length""")
    assert spill == 0, f"{size} a planet spills out of its sign"
    assert page.locator("#main-chart [data-point]").evaluate_all("els => Math.min(...els.map(e => parseFloat(getComputedStyle(e).fontSize)))") >= 13
    if SIZES[size][0] < 900:
        page.locator('[data-action="zoom-chart"]').click()
        assert page.locator("#main-chart .kundli").bounding_box()["width"] >= 600 and page.evaluate(NO_SIDEWAYS)      # the enlarged chart scrolls inside its own frame
        assert page.locator('#main-chart [data-point="Moon"] .deg').is_visible()
        page.locator('[data-action="zoom-chart"]').click()
    page.locator('#main-chart [data-point="Moon"]').click(); check("planet panel")
    assert "Chandra" in page.locator("#profile").inner_text()
    page.locator('button[data-varga="9"]').click(); check("navamsa")
    with page.expect_download() as d:
        page.locator('#downloads-card [data-action="download-kundli"]').click()
    path = tmp_path / "k.pdf"
    d.value.save_as(path)
    assert path.read_bytes()[:5] == b"%PDF-"
    _tab(page, "planets"); check("planets")
    _tab(page, "dasha"); page.locator("#period-card .msg-head").wait_for(); check("dasha")
    assert page.locator(".timeline .seg").evaluate_all("els => Math.min(...els.map(e => e.getBoundingClientRect().height))") >= 44
    _tab(page, "areas"); page.locator('#area-grid [data-area="career"]').click(); page.locator("#area-reading .direct").wait_for(); check("area")
    _tab(page, "ask"); page.fill("#chat-input", "Tell me about my 10th house"); page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".msg.bot .direct").first.wait_for(); check("ask")
    _tab(page, "learn"); check("learn")
    _tab(page, "settings"); check("settings")
    small = page.evaluate("""() => [...document.querySelectorAll('button:not(.body-chip), select, input:not([type=checkbox]), summary')].filter(e => {
        const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.height < 43.5; }).map(e => (e.className || e.tagName) + ' ' + e.textContent.trim().slice(0, 20))""")
    assert small == [], f"{size} {small}"
    assert page.errors == [] and len(seen) == 10
    ctx.close()


def test_A11Y_001_keyboard_reaches_the_chart_and_text_has_contrast(live_server, browser):
    ctx, page = _page(browser)
    _open(page, live_server)
    _tab(page, "kundli")
    page.locator('#main-chart [data-point="Sun"]').focus()
    page.keyboard.press("Enter")
    assert page.locator('#main-chart [data-point="Sun"]').get_attribute("aria-pressed") == "true" and "Sūrya" in page.locator("#profile").inner_text()
    assert page.locator("#main-chart .kundli").get_attribute("aria-label")

    ratio = page.evaluate("""() => { const lum = c => { const v = c.match(/[\\d.]+/g).slice(0, 3).map(x => { x /= 255; return x <= .03928 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4); }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
        const pairs = ['.muted', '.small', 'p', '.sname', '.hnum', '.credit', '.btn', '.btn.quiet'].map(s => document.querySelector(s)).filter(Boolean).map(e => { let bg = e, col = 'rgba(0, 0, 0, 0)';
          while (bg && (col = getComputedStyle(bg).backgroundColor) === 'rgba(0, 0, 0, 0)') bg = bg.parentElement; const a = lum(getComputedStyle(e).color), b = lum(col || 'rgb(246,247,245)');
          return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); }); return Math.min(...pairs); }""")
    assert ratio >= 4.5, ratio
    ctx.close()
