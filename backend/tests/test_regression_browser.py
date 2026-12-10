"""The whole journey in a real browser, on phone, tablet and desktop. Each test carries the ID used in
docs/END_TO_END_TEST_REPORT.md. Skipped when Playwright or a browser is not installed. The birth used is invented.
"""
import json
from pathlib import Path
import re
from io import BytesIO

import pytest
from fastapi.testclient import TestClient

from jyotisha.api import app

client = TestClient(app)
BODY = {"birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.9716, "longitude": 77.5946, "place_name": "Bengaluru, India"}
SIZES = {"w320": (320, 640), "w360": (360, 740), "w375": (375, 667), "w390": (390, 800), "w414": (414, 896), "w430": (430, 932),
         "landscape": (844, 390), "w768": (768, 1024), "tablet": (820, 1100), "w1024": (1024, 768), "desktop": (1366, 850)}
TABS = [("dashboard", "Overview"), ("kundli", "Birth Chart"), ("planets", "Planets"), ("dasha", "Dasha"), ("areas", "Life Areas"),
        ("ask", "Ask Jyotisha"), ("learn", "Learn"), ("downloads", "Downloads"), ("settings", "Settings")]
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


def _with_counter(page, base):
    """Serve the page as it is served when visit counting is on, with a recorder in place of GoatCounter."""
    page.add_init_script("window.__gc = []; window.goatcounter = { count: function (o) { window.__gc.push(o); } };")

    def handle(route):
        resp = route.fetch()
        route.fulfill(response=resp, body=resp.text().replace("<head>", '<head>\n<meta name="visit-counter" content="goatcounter">', 1))
    page.route(base + "/", handle)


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
    body = page.locator("body").inner_text()      # the landing page never uses the regional name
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
    assert page.locator("#area-grid .area-card .n").all_inner_texts()[:3] == ["Self, Health & Vitality", "Career, Profession & Purpose", "Wealth, Income & Financial Stability"]
    page.locator('#area-grid [data-area="life_phases_timing"]').click()
    _until(page, lambda: "The periods running now".lower() in page.locator("#area-reading").inner_text().lower())
    assert "major period" in page.locator("#area-reading").inner_text() and "Areas given traditional emphasis now".lower() in page.locator("#area-reading").inner_text().lower()
    for key in ("career_profession_purpose", "marriage_partnership", "spirituality_inner_growth"):
        page.locator(f'#area-grid [data-area="{key}"]').click()
        want = client.post("/v1/area", json={**BODY, "area": key}).json()
        _until(page, lambda: want["direct_answer"] in page.locator("#area-reading").inner_text())
        page.locator("#area-deep > summary").click()                                       # the traditional detail opens on request
        reading = page.locator("#area-reading").inner_text()
        simple = page.locator("#area-simple").inner_text()
        assert "IN SIMPLE WORDS" in simple.upper() and "A PRACTICAL EXAMPLE" in simple.upper() and "does not say that anything happened or will happen" in simple
        assert want["simple"]["what"] in simple and page.locator("#area-chart").get_attribute("open") is not None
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
    assert d.value.suggested_filename == "Janma-Kundali.pdf"
    page.get_by_text("Saved to your Downloads folder").wait_for()                          # a visible confirmation
    reader, pages = _pdf_pages(path)
    assert len(pages) == 1 and round(float(reader.pages[0].mediabox.width)) == 842 and reader.pages[0].mediabox.width > reader.pages[0].mediabox.height
    for name, g in chart["record"]["grahas"].items():
        assert f"{g['rashi']} {g['degrees_in_rashi_dms'].split(chr(39))[0]}′ {g['nakshatra']} ({g['pada']})" in pages[0], name
    _tab(page, "dasha")
    assert chart["running"]["antardasha"]["lord"] in page.locator("#now-card").inner_text() and "CURRENT ANTARDASHA" in pages[0]
    ctx.close()


def test_E2E_014_downloads_tab_gives_all_three_reports_and_a_zip(live_server, browser, chart, tmp_path):
    import zipfile
    ctx, page = _page(browser)
    _open(page, live_server)
    page.locator('#explore-card, #app').first.wait_for()
    page.locator('[data-action="open-downloads"]').first.click()                           # reachable from the Overview
    assert page.get_by_role("heading", name="Your birth chart reports").is_visible()
    intro = page.locator("#downloads-for").inner_text()
    fp = re.search(r"fingerprint ([0-9a-f]{16})", intro).group(1)                          # the fingerprint of the chart on screen
    assert "January 15, 1990" in intro and "Bengaluru" in intro
    assert page.locator(".dl-card").count() == 3
    want = {"kundali": ("Janma-Kundali.pdf", 1), "essential": ("Janma-Patrika-Essential.pdf", 3), "comprehensive": ("Janma-Patrika-Comprehensive.pdf", None)}
    texts = {}
    for kind, (name, n) in want.items():
        card = page.locator(f'.dl-card[data-report="{kind}"]')
        assert "Not generated yet" in card.locator(".dl-status").inner_text() and name in card.inner_text() and "PDF" in card.inner_text()
        with page.expect_download() as d:
            card.locator(f'[data-action="download-{kind}"]').click()
        path = tmp_path / d.value.suggested_filename
        d.value.save_as(path)
        assert d.value.suggested_filename == name
        _until(page, lambda: "Last generated today at" in card.locator(".dl-status").inner_text())
        _, pages = _pdf_pages(path)
        assert (len(pages) == n if n else len(pages) >= 14) and f"{len(pages)} page" in card.locator(".dl-status").inner_text()
        assert fp in card.locator(".dl-status").inner_text()
        texts[kind] = " ".join(pages)
        assert card.locator(f'[data-action="view-{kind}"]').count() == 1
    # The same canonical values in all three files and on the screen.
    b = chart["record"]["birth_identity"]
    for kind, text in texts.items():
        assert fp in text, kind
        assert b["janma_nakshatra"] in text and b["lagna"] in text and "26°08" in text, kind
        for name, g in chart["record"]["grahas"].items():
            assert g["degrees_in_rashi_dms"].split("'")[0] in text, (kind, name)
    assert "Yoga analysis" in texts["comprehensive"] and "Words used in this report" in texts["comprehensive"] and "IN SIMPLE WORDS" in texts["essential"]
    with page.expect_download() as d:
        page.locator('[data-action="download-zip"]').click()
    z = tmp_path / d.value.suggested_filename
    d.value.save_as(z)
    assert d.value.suggested_filename == "Janma-Patrika-Reports.zip"
    assert sorted(zipfile.ZipFile(z).namelist()) == ["Janma-Kundali.pdf", "Janma-Patrika-Comprehensive.pdf", "Janma-Patrika-Essential.pdf"]
    _until(page, lambda: "Saved to your Downloads folder" in page.locator("#zip-status").inner_text())
    _tab(page, "kundli")
    page.locator('button[data-varga="10"]').click()
    with page.expect_download() as d:
        page.locator('[data-action="download-chart"]').click()
    assert d.value.suggested_filename == "Janma-Patrika-D10.pdf" and page.locator('[data-action="print"]').count() == 1
    assert page.errors == []
    ctx.close()


def test_E2E_015_a_failed_report_shows_an_error_and_never_a_saved_state(live_server, browser):
    ctx, page = _page(browser)
    _open(page, live_server)
    _tab(page, "downloads")
    page.route("**/v1/report.pdf**", lambda route: route.fulfill(status=500, content_type="application/json", body='{"detail": {"error": "export_mismatch", "message": "The report was not created."}}'))
    card = page.locator('.dl-card[data-report="essential"]')
    card.locator('[data-action="download-essential"]').click()
    card.locator('.notice.error').wait_for()
    assert "Nothing was saved" in card.locator(".notice.error").inner_text() and "Not generated yet" in card.locator(".dl-status").inner_text()
    assert card.locator('[data-action="download-essential"]').inner_text() == "Try again" and card.locator('[data-action="download-essential"]').is_enabled()
    page.unroute("**/v1/report.pdf**")
    with page.expect_download():
        card.locator('[data-action="download-essential"]').click()                         # the retry works
    _until(page, lambda: "Last generated" in card.locator(".dl-status").inner_text())
    ctx.close()


def test_E2E_016_glossary_term_help_and_three_levels_of_explanation(live_server, browser, chart):
    ctx, page = _page(browser, "w390")
    _open(page, live_server)
    help_btn = page.locator('#identity-card .term-help[data-term="Nakshatra"]')
    help_btn.click()                                                                       # explained in place, without leaving the page
    pop = page.locator("#identity-card .term-pop").inner_text()
    assert "star groups" in pop and chart["record"]["birth_identity"]["janma_nakshatra"] in pop
    help_btn.click()
    assert page.locator("#identity-card .term-pop").count() == 0
    _tab(page, "learn")
    assert page.locator("#glossary details.gloss").count() == 22
    terms = page.locator("#glossary details.gloss").evaluate_all("els => els.map(e => e.dataset.term)")
    for t in ("Rashi", "Lagna", "Nakshatra", "Pada", "Graha", "Bhava", "House lord", "Dispositor", "Drishti", "Conjunction", "Exaltation", "Debilitation", "Retrograde",
              "Combustion", "Yoga", "Mahadasha", "Antardasha", "Pratyantardasha", "Varga", "Navamsa", "Ayanamsha", "Rahu and Ketu"):
        assert t in terms, t
    page.locator('#glossary details[data-term="Dispositor"] > summary').click()
    body = page.locator('#glossary details[data-term="Dispositor"]').inner_text()
    assert "In your chart." in body and "Traditional meaning." in body and "Simha" in body
    _tab(page, "dasha")
    simple = page.locator("#dasha-simple").inner_text()
    assert "WHAT A DASHA IS" in simple.upper() and "HOW THE THREE LEVELS WORK TOGETHER" in simple.upper() and "Rahu" in simple and "good or bad" in simple
    _tab(page, "planets")
    assert page.locator("#planet-cards .planet-card").count() == 10 and not page.locator(".planets-table-card").first.is_visible()      # cards on a phone, never a squeezed table
    page.locator('#planet-cards .planet-card[data-planet="Saturn"] > summary').click()
    card = page.locator('#planet-cards .planet-card[data-planet="Saturn"]').inner_text()
    assert "IN SIMPLE WORDS" in card.upper() and "IN YOUR CHART" in card.upper() and "A PRACTICAL EXAMPLE" in card.upper() and "Dhanu" in card
    _tab(page, "areas")
    assert page.locator("#yoga-card details.yoga").count() == sum(1 for y in chart["yogas"] if y["status"] == "Established under the selected rule") == 4
    page.locator("#yoga-card details.yoga > summary").first.click()
    assert "Met." in page.locator("#yoga-card details.yoga").first.inner_text() and "Source." in page.locator("#yoga-card details.yoga").first.inner_text()
    card = page.locator("#yoga-card").inner_text()
    assert "Partially met (5)" in card and "Not evaluated (1)" in card and "fully established" not in card.lower()
    page.locator('#yoga-card details[data-yoga="YOGA_VIPARITA_RAJA"] > summary').click()
    assert "Form present. Vimala" in page.locator('#yoga-card details[data-yoga="YOGA_VIPARITA_RAJA"]').inner_text()
    assert page.evaluate(NO_SIDEWAYS) and page.errors == []
    ctx.close()


def test_GA_001_usage_events_fire_once_per_success_with_fixed_names_only(live_server, browser):
    """A stand in for GoatCounter records every call. The real dashboard is checked by hand after deployment."""
    ctx, page = _page(browser)
    _with_counter(page, live_server)
    events = lambda: [e["path"] for e in page.evaluate("window.__gc") if e.get("event")]
    page.goto(live_server)
    page.locator("#sample-chart .kundli").wait_for()
    assert events() == []                                                                  # opening the page and seeing the sample count nothing
    _fill(page, hhmm=None)
    page.get_by_role("button", name="Calculate my chart").click()
    page.locator('.notice.error[role="alert"]').wait_for()
    assert events() == []                                                                  # an invalid form counts nothing
    page.fill("#btime", "06:30")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    assert events() == ["birth-chart-generated"]
    page.get_by_role("button", name="Something is incorrect. Edit my birth details").click()
    page.fill("#btime", "07:15")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    assert events() == ["birth-chart-generated"] * 2                                       # an edited chart counts again
    page.get_by_role("button", name="These are correct. Open my chart").click()
    page.locator("#area-grid").wait_for()
    for key in ("kundli", "planets", "dasha", "settings", "downloads"):
        _tab(page, key)
    assert events() == ["birth-chart-generated"] * 2                                       # moving between tabs counts nothing
    for kind in ("kundali", "essential", "comprehensive", "kundali"):
        with page.expect_download():
            page.locator(f'[data-action="download-{kind}"]').click()
        _until(page, lambda: page.locator(f'[data-action="download-{kind}"]').is_enabled())
    assert events()[2:] == ["pdf-download-option-1", "pdf-download-option-2", "pdf-download-option-3", "pdf-download-option-1"]
    page.route("**/v1/report.pdf**", lambda route: route.fulfill(status=500, content_type="application/json", body='{"detail": {"message": "x"}}'))
    page.locator('[data-action="download-essential"]').click()
    page.locator('.dl-card[data-report="essential"] .notice.error').wait_for()
    assert len(events()) == 6                                                              # a failed report counts nothing
    page.unroute("**/v1/report.pdf**")
    page.reload()
    page.wait_for_timeout(1500)
    sent = page.evaluate("window.__gc")
    assert [e["path"] for e in sent if e.get("event")] == []                               # a reload of a saved chart is not a new chart
    ctx.close()


def test_GA_002_events_carry_no_birth_detail_and_the_page_works_without_the_counter(live_server, browser):
    ctx, page = _page(browser)
    _with_counter(page, live_server)
    _open(page, live_server)
    _tab(page, "downloads")
    with page.expect_download():
        page.locator('[data-action="download-kundali"]').click()
    sent = json.dumps(page.evaluate("window.__gc"))
    for secret in ("1990", "06:30", "6.30", "Bengaluru", "12.97", "77.59", "Dhanu", "Simha", "Purva", "Phalguni"):
        assert secret not in sent, secret
    allowed = {"birth-chart-generated", "pdf-download-option-1", "pdf-download-option-2", "pdf-download-option-3", "pdf-download-all-zip",
               "pdf-download-single-chart", "question-asked"}
    for e in page.evaluate("window.__gc"):
        assert set(e) <= {"path", "title", "referrer", "event", "no_session"}
        if e.get("event"):
            assert e["path"] in allowed and e["no_session"] is True and e["title"] == e["path"]
        else:
            assert e["path"].startswith("/")
    ctx.close()
    ctx, page = _page(browser)                                                             # no counter present at all
    _open(page, live_server)
    _tab(page, "downloads")
    with page.expect_download() as d:
        page.locator('[data-action="download-kundali"]').click()
    assert d.value.suggested_filename == "Janma-Kundali.pdf" and page.errors == []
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
    _tab(page, "areas"); page.locator('#area-grid [data-area="career_profession_purpose"]').click(); page.locator("#area-reading .direct").wait_for(); check("area")
    _tab(page, "ask"); page.fill("#chat-input", "Tell me about my 10th house"); page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".msg.bot .direct").first.wait_for(); check("ask")
    _tab(page, "learn"); check("learn")
    _tab(page, "downloads"); check("downloads")
    assert page.locator(".dl-card").count() == 3
    with page.expect_download() as d:
        page.locator('[data-action="download-essential"]').click()
    assert d.value.suggested_filename == "Janma-Patrika-Essential.pdf"
    if SIZES[size][0] <= 430:
        _tab(page, "areas")
        cols = page.locator("#area-grid").evaluate("e => getComputedStyle(e).gridTemplateColumns.split(' ').length")
        assert cols == 1, f"{size} life area cards are not in one column"
    _tab(page, "settings"); check("settings")
    small = page.evaluate("""() => [...document.querySelectorAll('button:not(.body-chip), select, input:not([type=checkbox]), summary')].filter(e => {
        const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.height < 43.5; }).map(e => (e.className || e.tagName) + ' ' + e.textContent.trim().slice(0, 20))""")
    assert small == [], f"{size} {small}"
    assert page.errors == [] and len(seen) == 11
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


def test_WAKE_001_engine_is_woken_in_the_background_with_bounded_retries(live_server, browser):
    ctx, page = _page(browser, "w390")
    calls = []
    state = {"fail": True}

    def health(route):
        calls.append(1)
        if state["fail"]:
            route.fulfill(status=503, content_type="application/json", body="{}")
        else:
            route.continue_()
    page.route("**/v1/health", health)
    page.goto(live_server)
    assert page.get_by_role("heading", name="Your Vedic birth chart, understood in depth.").is_visible()      # the page never waits for the engine
    page.locator("#sample-chart .kundli").wait_for()
    assert page.locator(".engine-note").count() == 0 or not page.locator(".engine-note").is_visible()         # nothing shown on the landing page
    page.get_by_role("button", name="Create my birth chart").first.click()
    page.wait_for_timeout(3200)
    note = page.locator(".engine-note")
    assert note.is_visible() and "Preparing your birth chart engine" in note.inner_text()
    assert 1 <= len(calls) <= 3                                                                               # one request at a time, spaced out
    state["fail"] = False
    _until(page, lambda: not note.is_visible(), tries=120)                                                     # it recovers without a reload
    n = len(calls)
    page.wait_for_timeout(2500)
    assert len(calls) == n                                                                                    # and stops asking once ready
    page.fill("#bdate", "1990-01-15"); page.fill("#bplace", "Bengal"); page.locator(".suggestions button", has_text="Bengaluru").first.click(); page.fill("#btime", "06:30")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    assert page.evaluate("typeof window.goatcounter") == "undefined" and page.errors == [] or all("503" in e for e in page.errors)
    ctx.close()


def test_WAKE_002_one_calculation_per_submit_and_none_while_moving_between_tabs(live_server, browser):
    ctx, page = _page(browser)
    seen = []
    page.on("request", lambda r: seen.append(r.url.split("/v1/")[1].split("?")[0]) if "/v1/" in r.url and r.method == "POST" else None)
    page.goto(live_server)
    _fill(page)
    page.get_by_role("button", name="Calculate my chart").dblclick()                                           # a double press still sends one request
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    assert seen.count("chart") == 1
    page.get_by_role("button", name="These are correct. Open my chart").click()
    page.locator("#area-grid").wait_for()
    for key in ("kundli", "planets", "dasha", "downloads", "settings", "dashboard", "kundli", "planets"):
        _tab(page, key)
    assert seen.count("chart") == 1 and "report.pdf" not in seen                                               # ordinary navigation recalculates nothing
    ctx.close()


@pytest.mark.parametrize("size", ["w320", "w390", "desktop"])
def test_HOME_001_understanding_jyotisha_introduction(live_server, browser, size):
    ctx, page = _page(browser, size)
    page.goto(live_server)
    page.locator("#sample-chart .kundli").wait_for()
    sec = page.locator("#understanding-jyotisha")
    assert sec.get_by_role("heading", name="Understanding Jyotisha").is_visible()
    text = sec.inner_text()
    assert ("Jyotisha, traditionally known as Vedic astrology, is an ancient Indian knowledge tradition that studies the relationship between celestial movements and human life. "
            "A birth chart, called a Janma Kundali, maps the positions of the planets at the time and place of birth.") in text
    assert "It offers a traditional framework for exploring personality, life themes, important periods and personal growth. The birth chart brings together several elements, including:" in text
    link = sec.locator("summary")
    assert link.inner_text().strip().startswith("Explore the key elements of Jyotisha") and link.evaluate("e => e.getBoundingClientRect().height") >= 44
    assert not sec.locator("li").first.is_visible()                                        # the five concepts stay folded until asked for
    link.click()
    items = [" ".join(t.split()) for t in sec.locator("li").all_inner_texts()]
    assert items == ["Rashi — Your Moon sign.", "Nakshatra — Your birth star.", "Lagna — Your ascendant or rising sign.",
                     "Grahas — The nine traditional planetary influences.", "Dasha — Planetary periods used to interpret different phases of life."]
    assert sec.get_by_text("Together, these elements form the foundation of traditional horoscope interpretation.").is_visible()
    assert page.url.rstrip("/") == live_server.rstrip("/") and page.locator("[role=dialog]").count() == 0      # opens in place
    link.click()
    assert not sec.locator("li").first.is_visible()
    link.focus(); page.keyboard.press("Enter")
    assert sec.locator("li").first.is_visible()                                            # works from the keyboard
    assert page.evaluate(NO_SIDEWAYS)
    # The page around it is unchanged. Hero first, the main action in it, then this section, then the steps.
    order = page.evaluate("[...document.querySelectorAll('#app > section')].map(s => s.className || s.getAttribute('aria-labelledby'))")
    assert order[0] == "hero" and order[1] == "about-jyotisha" and order[2] == "how-title"
    assert page.locator(".hero").get_by_role("button", name="Create my birth chart").is_visible()
    assert page.locator(".about-jyotisha .card, .about-jyotisha img, .about-jyotisha svg").count() == 0
    hero_font = page.locator("#how-title").evaluate("e => getComputedStyle(e).fontFamily")
    assert page.locator("#about-title").evaluate("e => getComputedStyle(e).fontFamily") == hero_font
    _fill(page)
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()               # chart creation still works
    assert page.errors == []
    ctx.close()


@pytest.mark.parametrize("size", ["w390", "desktop"])
def test_HOME_002_sample_caption_and_three_free_reports(live_server, browser, size):
    ctx, page = _page(browser, size)
    page.goto(live_server)
    page.locator("#sample-chart .kundli").wait_for()
    cap = page.locator(".sample-caption").inner_text()
    assert "Explore a sample Janma Kundali" in cap
    assert "See how your birth details translate into a Vedic birth chart, with planetary positions, Lagna, Rashi, Nakshatra and Dasha." in cap
    assert "Illustrative birth details, calculated using the same engine as your chart. Sample chart: 15 January 1990, 6:30 am, Bengaluru \u2014 an invented birth." in cap
    assert "South Indian" not in page.locator("#app").inner_text()                             # the landing page speaks to anyone interested in Vedic astrology
    centre = page.locator("#sample-chart .center").inner_text()
    assert "Lagna" in centre and "Moon in" in centre                                           # the chart itself is still the real one
    sec = page.locator("#free-reports")
    assert sec.get_by_role("heading", name="Three free PDF reports", exact=True).is_visible()
    text = " ".join(sec.inner_text().split())
    assert "Choose the level of detail you want. All three are included with your Janma Patrika." in text and "Download, save and revisit anytime." in text
    assert [" ".join(t.split()) for t in sec.locator("li").all_inner_texts()] == ["Traditional One-page Kundali", "Essential Key chart details", "Comprehensive In-depth report"]
    assert sec.locator(".free-tag").count() == 1 and sec.locator(".free-tag").inner_text().upper() == "FREE"
    assert sec.locator(".card, button, .step-n").count() == 0 and "01" not in text and "PDF DOWNLOAD" not in text.upper()
    assert len(text) < 260                                                                    # short. The detail lives on the Downloads tab
    box = sec.bounding_box()
    prev = page.locator(".feature").last.bounding_box()
    assert box["y"] - (prev["y"] + prev["height"]) >= 36                                       # clear of the feature grid above
    cols = len({round(li.bounding_box()["x"]) for li in sec.locator("li").all()})
    assert cols == (1 if SIZES[size][0] <= 560 else 3)
    assert box["height"] <= (330 if SIZES[size][0] <= 560 else 230)                            # compact, secondary to the features
    js = (Path(__file__).resolve().parents[1] / "jyotisha" / "web" / "app.js").read_text()
    for title in ("Traditional Janma Kundali", "Essential Janma Patrika", "Comprehensive Janma Patrika"):
        assert title in js                                                                    # the same three reports the Downloads tab offers
    order = page.evaluate("[...document.querySelectorAll('#app > section')].map(s => s.id || s.className || s.getAttribute('aria-labelledby'))")
    assert order.index("free-reports") == [i for i, o in enumerate(order) if o == "what-title"][0] + 1
    assert page.locator(".feature").count() == 6 and page.locator(".hero").get_by_role("button", name="Create my birth chart").is_visible()
    assert page.evaluate(NO_SIDEWAYS) and page.errors == []
    ctx.close()


def test_HOME_003_sample_chart_opens_in_full_without_saving_or_counting(live_server, browser, tmp_path):
    ctx, page = _page(browser)
    _with_counter(page, live_server)
    page.goto(live_server)
    page.locator('[data-action="open-sample"]').click()
    page.locator("#area-grid").wait_for()
    banner = page.locator("#sample-banner").inner_text()
    assert "Sample chart." in banner and "Illustrative birth details" in banner and "Nothing here describes you." in banner
    sample = client.get("/v1/sample").json()["record"]["birth_identity"]
    assert sample["janma_nakshatra"] in page.locator("#identity-card").inner_text()
    assert page.locator('#main-nav [data-tab="settings"]').count() == 0
    for key in ("kundli", "planets", "dasha", "areas", "downloads"):
        _tab(page, key)
        assert page.locator("#sample-banner").is_visible(), key                                # every screen says it is a sample
    _tab(page, "areas")
    page.locator('#area-grid [data-area="career_profession_purpose"]').click()
    page.locator("#area-reading .direct").wait_for()
    _tab(page, "downloads")
    with page.expect_download() as d:
        page.locator('[data-action="download-kundali"]').click()
    assert d.value.suggested_filename == "Janma-Kundali.pdf"
    assert page.evaluate(f"localStorage.getItem('{STORE}')") is None                           # nothing saved
    assert [e["path"] for e in page.evaluate("window.__gc") if e.get("event")] == []           # nothing counted as a chart or a download
    page.locator('[data-action="sample-create"]').click()
    assert page.locator("#bdate").input_value() == "" and page.locator("#sample-banner").count() == 0      # the form opens empty, not prefilled with the sample
    page.fill("#bdate", "1985-03-02"); page.fill("#bplace", "Chenn"); page.locator(".suggestions button", has_text="Chennai").first.click(); page.fill("#btime", "09:15")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    assert [e["path"] for e in page.evaluate("window.__gc") if e.get("event")] == ["birth-chart-generated"]
    assert page.errors == []
    ctx.close()


def test_HOME_004_closing_the_sample_returns_to_the_landing_page(live_server, browser):
    ctx, page = _page(browser, "w390")
    page.goto(live_server)
    page.locator('[data-action="open-sample"]').click()
    page.locator("#area-grid").wait_for()
    assert page.evaluate(NO_SIDEWAYS)
    page.locator('[data-action="sample-close"]').click()
    page.get_by_role("heading", name="Your Vedic birth chart, understood in depth.").wait_for()
    assert page.locator("#sample-banner").count() == 0 and page.locator("#main-nav").is_hidden()
    assert page.evaluate(f"localStorage.getItem('{STORE}')") is None and page.errors == []
    page.reload()
    page.get_by_role("heading", name="Your Vedic birth chart, understood in depth.").wait_for()      # a reload does not reopen the sample as if it were the visitor's chart
    ctx.close()


def test_GA_003_the_six_step_counting_sequence_in_one_browser_session(live_server, browser):
    """The sequence set out for acceptance. Counts are read from a recorder standing in for GoatCounter."""
    ctx, page = _page(browser)
    _with_counter(page, live_server)
    charts = lambda: [e for e in page.evaluate("window.__gc") if e.get("event") and e["path"] == "birth-chart-generated"]
    page.goto(live_server)

    def generate(date, hhmm, typed, pick, first=False):
        if first:
            page.get_by_role("button", name="Create my birth chart").first.click()
        page.fill("#bdate", date)
        if page.locator("#bplace").count():
            page.fill("#bplace", typed)
            page.locator(".suggestions button", has_text=pick).first.click()
        page.fill("#btime", hhmm)
        page.get_by_role("button", name="Calculate my chart").click()
        page.get_by_role("heading", name="Verify your birth identity").wait_for()

    generate("1990-01-15", "06:30", "Bengal", "Bengaluru", first=True)
    assert len(charts()) == 1                                                              # first successful generation
    page.get_by_role("button", name="Something is incorrect. Edit my birth details").click()
    generate("1985-03-02", "09:15", "Bengal", "Bengaluru")
    assert len(charts()) == 2                                                              # different birth details
    page.get_by_role("button", name="Something is incorrect. Edit my birth details").click()
    generate("1990-01-15", "06:30", "Bengal", "Bengaluru")
    assert len(charts()) == 3                                                              # the first details again. Counted again, never deduplicated
    page.get_by_role("button", name="Something is incorrect. Edit my birth details").click()
    page.fill("#bdate", "2999-01-01")
    page.get_by_role("button", name="Calculate my chart").click()
    page.locator('.notice.error[role="alert"]').wait_for()
    assert len(charts()) == 3                                                              # an invalid generation
    page.fill("#bdate", "1990-01-15")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    assert len(charts()) == 4
    page.get_by_role("button", name="These are correct. Open my chart").click()
    page.locator("#area-grid").wait_for()
    page.reload()                                                                          # refresh, which also reopens the saved chart
    page.locator("#area-grid").wait_for()
    assert [e["path"] for e in page.evaluate("window.__gc") if e.get("event")] == []       # a fresh page load. No chart event from the refresh or the reopen
    assert all(e["no_session"] is True and e["event"] is True for e in page.evaluate("window.__gc") if e.get("event"))
    _tab(page, "ask")
    page.fill("#chat-input", "Tell me about my career"); page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".msg.bot .direct").first.wait_for()
    _tab(page, "downloads")
    with page.expect_download():
        page.locator('[data-action="download-zip"]').click()
    _until(page, lambda: "Saved" in page.locator("#zip-status").inner_text())
    sent = page.evaluate("window.__gc")
    assert [e["path"] for e in sent if e.get("event")] == ["question-asked", "pdf-download-all-zip"]
    views = [e["path"] for e in sent if not e.get("event")]
    assert views and all(v.startswith("/") for v in views)                                 # page views stay separate from events
    ctx.close()
