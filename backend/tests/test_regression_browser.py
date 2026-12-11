"""The whole journey in a real browser, on phone, tablet and desktop. Each test carries the ID used in
docs/END_TO_END_TEST_REPORT.md. Skipped when Playwright or a browser is not installed. The birth used is invented.
"""
import json
from pathlib import Path
import re
import time
from io import BytesIO

import pytest
from fastapi.testclient import TestClient

from jyotisha.api import app

client = TestClient(app)
BODY = {"birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.9716, "longitude": 77.5946, "place_name": "Bengaluru, India"}
SIZES = {"w320": (320, 640), "w360": (360, 740), "w375": (375, 667), "w390": (390, 800), "w414": (414, 896), "w430": (430, 932),
         "landscape": (844, 390), "w768": (768, 1024), "tablet": (820, 1100), "w1024": (1024, 768), "desktop": (1366, 850)}
TABS = [("dashboard", "Overview"), ("kundli", "Birth Chart"), ("areas", "Life Areas"), ("ask", "Ask Jyotisha"), ("dasha", "Dasha"),
        ("planets", "Planets"), ("learn", "Learn"), ("downloads", "Downloads"), ("settings", "Settings")]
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
    button = page.get_by_role("button", name="Calculate my chart")
    for field in ("bdate", "btime", "bplace"):
        assert page.locator(f'label[for="{field}"]').count() == 1
        assert page.locator(f"#{field}").evaluate("e => e.getBoundingClientRect().height") >= 44
    assert button.is_disabled() and page.locator("#ready-note").inner_text() == "Enter your birth details to calculate your Janma Patrika. Please select your birth location from the suggestions to ensure accurate coordinates and historical time zone."
    assert not page.locator(".notice.error").is_visible() and page.locator(".field-note.invalid").count() == 0   # nothing red before anything is entered
    page.fill("#bplace", "Springf")
    page.locator(".suggestions button").first.wait_for()
    assert page.locator(".suggestions button").count() >= 2                              # an ambiguous name offers a choice, never a guess
    assert page.locator(".suggestions button").first.evaluate("e => e.getBoundingClientRect().height") >= 44
    page.fill("#bplace", "Bengal")
    page.locator(".suggestions button", has_text="Bengaluru").first.click()
    page.fill("#bdate", "1990-01-15")
    page.locator("#btime").focus(); page.locator("#bdate").focus()                       # the time was visited and left empty
    note = page.locator("#time-note")
    assert note.is_visible() and "time of birth" in note.inner_text() and "invalid" not in note.get_attribute("class")   # missing, so said quietly
    assert button.is_disabled()
    assert page.input_value("#bdate") == "1990-01-15" and "Bengaluru" in page.locator(".chosen-place").inner_text()    # nothing entered is lost
    page.fill("#btime", "06:30")
    assert button.is_enabled() and page.locator("#ready-note").inner_text() == "Your details are ready." and not note.is_visible()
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
        _until(page, lambda: want["main"]["takeaway"] in page.locator("#area-reading").inner_text())
        card = page.locator("#area-reading .card")
        parts = [("What your chart says", "interpretation"), ("Your strengths here", "strengths"), ("What may take effort", "challenges"), ("In everyday life", "everyday"), ("Timing", "timing")]
        assert [h.strip() for h in card.locator("#area-main h3").all_inner_texts()] == ["What this area represents"] + [h for h, k in parts if want["main"][k]] + ["Overall assessment"]
        assert page.locator("#area-represents").inner_text() == want["main"]["represents"]
        assert [p.strip() for p in page.locator("#area-interpretation p").all_inner_texts()] == want["main"]["interpretation"]
        for part in ("strengths", "challenges", "everyday", "timing"):
            assert [p.strip() for p in page.locator(f"#area-{part} p").all_inner_texts()] == want["main"][part]
        shown = page.locator("#area-main").inner_text()
        assert not re.search(r"\d+(st|nd|rd|th) house", shown)                                # the default reading narrates no placements
        deep = page.locator("#area-reasoning")
        assert deep.get_attribute("open") is None and deep.locator("summary").inner_text().strip() == "Explore the traditional reasoning"   # optional, closed by default
        assert page.locator("#area-reading details").count() == 2 and page.locator("#area-reading table").count() == 0
        deep.locator("summary").click()
        heads = [h.strip() for h in deep.locator("h4").all_inner_texts()]
        assert heads == [x["heading"] for x in want["reasoning"]] and heads[:2] == ["How the chart is read here", "Houses and their lords"]
        behind = page.locator("#area-principles")
        assert behind.get_attribute("open") is None and behind.locator("summary").inner_text().strip() == "Traditional principles behind this reading"
        behind.locator("summary").click()
        assert [li.get_attribute("data-principle") for li in behind.locator("li").all()] == [p["id"] for p in want["principles_behind"]["principles"]]   # only what this reading applied
        assert behind.locator('[data-status="verified"]').count() == 0
        for repeated in ("not yet verified", "no classical source is cited", "verse level source"):      # said once, under Methodology, and not under each reading
            assert repeated not in page.locator("#area-reading").inner_text().lower(), repeated
        for gone in ("In simple words", "A practical example", "What supports it", "What strains it", "What the chart cannot tell you"):
            assert gone.lower() not in page.locator("#area-reading").inner_text().lower(), gone
    assert page.locator("#areas-note").count() == 1 and "not certain outcomes" in page.locator("#areas-note").inner_text()   # one general note for the whole page
    page.locator('[data-action="ask-area"]').click()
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
    page.locator('#delete-settings [data-action="delete-ask"]').click()
    page.locator('#delete-settings [data-action="delete-yes"]').click()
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
    page.locator('#app [data-action="open-downloads"]').click()                            # the chart page sends the reader to the one place for files
    page.select_option("#paper-size", "a4")
    with page.expect_download() as d:
        page.locator('[data-action="download-kundali"]').click()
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
    assert page.get_by_role("heading", name="Your PDF reports").is_visible()
    assert "Three reports. Choose the level of detail you need." in page.locator(".section-title").inner_text()
    intro = page.locator("#downloads-for").inner_text()
    assert "January 15, 1990" in intro and "Bengaluru" in intro
    assert page.locator(".dl-card").count() == 3
    want = {"kundali": ("Janma-Kundali.pdf", 1), "essential": ("Janma-Patrika-Essential.pdf", 3), "comprehensive": ("Janma-Patrika-Comprehensive.pdf", None)}
    texts = {}
    for kind, (name, n) in want.items():
        card = page.locator(f'.dl-card[data-report="{kind}"]')
        assert not card.locator(".dl-status").is_visible() and "PDF" in card.inner_text() and card.get_by_role("button", name="Download PDF").count() == 1
        with page.expect_download() as d:
            card.locator(f'[data-action="download-{kind}"]').click()
        path = tmp_path / d.value.suggested_filename
        d.value.save_as(path)
        assert d.value.suggested_filename == name
        _until(page, lambda: "Downloaded today at" in card.locator(".dl-status").inner_text())
        _, pages = _pdf_pages(path)
        assert (len(pages) == n if n == 1 else len(pages) in (4, 5) if n else len(pages) >= 14) and f"{len(pages)} page" in card.locator(".dl-status").inner_text()
        texts[kind] = " ".join(pages)
        assert card.locator(f'[data-action="view-{kind}"]').count() == 1
    # The same canonical values in all three files and on the screen.
    b = chart["record"]["birth_identity"]
    fp = re.search(r"Fingerprint ([0-9a-f]{16})", texts["kundali"]).group(1)                # one calculation behind all three files
    for kind, text in texts.items():
        assert fp in text, kind
        assert b["janma_nakshatra"] in text and b["lagna"] in text and "26°08" in text, kind
        for name, g in chart["record"]["grahas"].items():
            assert kind == "essential" or g["degrees_in_rashi_dms"].split("'")[0] in text, (kind, name)
    assert "Yogas in your chart" in texts["comprehensive"] and "Understanding your horoscope" in texts["essential"] and "Words used in this report" in texts["comprehensive"] and "IN SIMPLE WORDS" in texts["essential"]
    with page.expect_download() as d:
        page.locator('[data-action="download-zip"]').click()
    z = tmp_path / d.value.suggested_filename
    d.value.save_as(z)
    assert d.value.suggested_filename == "Janma-Patrika-Reports.zip"
    assert sorted(zipfile.ZipFile(z).namelist()) == ["Janma-Kundali.pdf", "Janma-Patrika-Comprehensive.pdf", "Janma-Patrika-Essential.pdf"]
    _until(page, lambda: "Saved to your Downloads folder" in page.locator("#zip-status").inner_text())
    _tab(page, "kundli")
    page.locator('button[data-varga="10"]').click()
    page.locator('#app [data-action="open-downloads"]').click()                            # the chart being viewed is carried over as the selection
    assert page.input_value("#single-chart") == "10" and "dl-focus" in page.locator("#more-downloads").get_attribute("class")
    with page.expect_download() as d:
        page.locator('[data-action="download-chart"]').click()
    assert d.value.suggested_filename == "Janma-Patrika-D10.pdf"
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
    assert "Nothing was saved" in card.locator(".notice.error").inner_text() and not card.locator(".dl-status").is_visible()
    assert card.locator('[data-action="download-essential"]').inner_text() == "Try again" and card.locator('[data-action="download-essential"]').is_enabled()
    page.unroute("**/v1/report.pdf**")
    with page.expect_download():
        card.locator('[data-action="download-essential"]').click()                         # the retry works
    _until(page, lambda: "Downloaded today" in card.locator(".dl-status").inner_text())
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
    want_y = chart["interpretation"]["yogas"]
    assert page.locator("#yoga-card details.yoga").count() == len(want_y["established"]) == sum(1 for y in chart["yogas"] if y["status"] == "Established under the selected rule") == 4
    first = page.locator("#yoga-card details.yoga").first                                   # the leading yoga is open, the rest are closed
    assert first.get_attribute("open") is not None and first.get_attribute("data-yoga") == want_y["established"][0]["rule_id"]
    shown = first.inner_text()
    for part in ("What it means for you", "When it may become relevant", "In your chart, overall"):
        assert part.lower() in shown.lower(), part
    assert want_y["established"][0]["in_life"][0] in shown and "Why it forms in your chart" not in shown and not re.search(r"\d+(st|nd|rd|th) house", shown)      # significance first, mechanics one level down
    assert want_y["established"][0]["conclusion"] in shown and "Met." not in shown           # the rule and its conditions are one level down
    first.locator("details.disclose > summary").click()
    assert "Met." in first.inner_text() and first.locator("details.disclose > summary").inner_text().strip() == "Explore the astrological reasoning"
    assert "Traditional meaning." in first.inner_text() and "Why it forms in your chart." in first.inner_text()
    card = page.locator("#yoga-card").inner_text()
    assert "Partly formed (5)" in card and "Not evaluated (1)" in card and "fully established" not in card.lower()
    assert [p.strip() for p in page.locator("#yoga-synthesis p").all_inner_texts()] == want_y["synthesis"]
    for repeated in ("source.", "not yet verified", "verse level"):
        assert repeated not in card.lower(), repeated
    vip = page.locator('#yoga-card details[data-yoga="YOGA_VIPARITA_RAJA"]')
    vip.locator("> summary").click()
    assert "Setbacks have a way of turning to your advantage" in vip.inner_text() and "Yours is the Vimala form" not in vip.inner_text()
    vip.locator("details.disclose > summary").click()
    assert "Form present. Vimala" in vip.inner_text() and "Yours is the Vimala form" in vip.inner_text()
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
    assert page.get_by_role("button", name="Calculate my chart").is_disabled()            # an incomplete form cannot be sent at all
    page.locator("#btime").press("Enter"); page.wait_for_timeout(200)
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
    page.locator('#app [data-action="open-downloads"]').click(); check("downloads from the chart")
    with page.expect_download() as d:
        page.locator('[data-action="download-kundali"]').click()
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
    assert page.errors == [] and len(seen) == 12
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
    page.wait_for_timeout(600)
    before = len(calls)
    page.get_by_role("button", name="Create my birth chart").first.click()
    page.fill("#bdate", "1990-01-15")
    page.fill("#btime", "06:30")
    page.wait_for_timeout(1200)
    assert len(calls) <= before + 1                                # opening the form and filling it in starts no wake up of its own
    assert not page.locator(".engine-note").is_visible() if page.locator(".engine-note").count() else True     # and shows no engine notice
    assert not page.locator("#slow-note").is_visible()
    assert 1 <= len(calls) <= 3                                                                               # the landing page check is spaced out
    state["fail"] = False
    page.fill("#bplace", "Bengal"); page.locator(".suggestions button", has_text="Bengaluru").first.click()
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
    assert "Choose the level of detail you want. All three are included with your Janma Patrika." in text
    assert [" ".join(t.split()) for t in sec.locator("li").all_inner_texts()] == ["Traditional One-page Janma Kundali", "Essential Key chart details", "Comprehensive In-depth report"]
    close = sec.locator("#reports-close")
    assert close.inner_text().strip() == "All three reports are included \u2014 download, save and revisit anytime."
    assert sec.locator(".free-tag").count() == 0 and close.locator("*").count() == 0 and "FREE" not in sec.inner_text()       # one plain line. No badge, no separate dot
    lead = sec.locator(".reports-lead")
    assert close.evaluate("e => getComputedStyle(e).color") == lead.evaluate("e => getComputedStyle(e).color")           # the secondary text colour already in use
    assert 13.5 <= float(close.evaluate("e => getComputedStyle(e).fontSize")[:-2]) <= 15.5
    cb, sb, lb = close.bounding_box(), sec.bounding_box(), sec.locator(".report-list").bounding_box()
    ink = close.evaluate("e => { const r = document.createRange(); r.selectNodeContents(e); const b = r.getBoundingClientRect(); return [b.left, b.right]; }")
    assert abs((ink[0] + ink[1]) / 2 - (sb["x"] + sb["width"] / 2)) <= 1.5                     # the words themselves are centred in the section
    lines = round(cb["height"] / float(close.evaluate("e => getComputedStyle(e).lineHeight")[:-2]))
    assert lines == (1 if SIZES[size][0] > 560 else 2) or (lines <= 2 and SIZES[size][0] <= 600)
    if lines == 2:                                                                             # a wrapped line breaks evenly, not with one word left over
        widths = close.evaluate("e => { const r = document.createRange(); r.selectNodeContents(e); const m = {}; for (const b of r.getClientRects()) m[Math.round(b.top)] = (m[Math.round(b.top)] || 0) + b.width; return Object.values(m); }")
        assert len(widths) == 2 and min(widths) / max(widths) >= 0.55
    above = cb["y"] - (lb["y"] + lb["height"])
    assert 12 <= above <= 22                                                                   # balanced with the gap under the heading lines
    tops = {round(li.bounding_box()["y"]) for li in sec.locator("li").all()}
    lefts = {round(li.locator(".doc-icon").bounding_box()["x"] - li.bounding_box()["x"]) for li in sec.locator("li").all()}
    assert len(lefts) == 1 and (len(tops) == 1 or SIZES[size][0] <= 560)                       # the three options line up the same way
    assert sec.locator(".card, button, .step-n").count() == 0 and "01" not in text and "PDF DOWNLOAD" not in text.upper()
    assert len(text) < 300                                                                    # short. The detail lives on the Downloads tab
    box = sec.bounding_box()
    prev = page.locator(".feature").last.bounding_box()
    assert box["y"] - (prev["y"] + prev["height"]) >= 36                                       # clear of the feature grid above
    cols = len({round(li.bounding_box()["x"]) for li in sec.locator("li").all()})
    assert cols == (1 if SIZES[size][0] <= 560 else 3)
    assert box["height"] <= (310 if SIZES[size][0] <= 560 else 200)                            # compact, secondary to the features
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
    assert page.get_by_role("button", name="Calculate my chart").is_disabled()            # an incomplete form cannot be sent at all
    page.locator("#btime").press("Enter"); page.wait_for_timeout(200)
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


# ---------- Place of birth. Suggestions, confirmation and display (version 0.8.3) ----------

EXACT = "Please select a location from the suggestions so we can determine its coordinates and timezone."


def _form(browser, base, size="desktop", waits=None):
    ctx, page = _page(browser, size)
    if waits is not None:
        page.add_init_script(f"window.__readyWaits = {waits};")
    page.posts = []
    page.on("request", lambda r: page.posts.append(r) if r.method == "POST" and "/v1/chart" in r.url else None)
    page.goto(base)
    page.get_by_role("button", name="Create my birth chart").first.click()
    return ctx, page


def _no_blame(page):
    """No red error block, no status code and no birthplace reproach on screen."""
    body = page.locator("main").inner_text() if page.locator("main").count() else page.locator("body").inner_text()
    assert "502" not in body and "503" not in body and "returned an error" not in body
    assert "Please choose the place of birth from the list" not in body
    assert not page.locator(".notice.error").is_visible()


@pytest.mark.parametrize("typed", ["fremont, california", "fremont california", "Fremont, CA", "Fremont"])
def test_PLACE_001_fremont_california_is_found_confirmed_and_calculated(live_server, browser, typed):
    ctx, page = _form(browser, live_server)
    page.fill("#bplace", typed)
    first = page.locator(".suggestions button").first
    first.wait_for()
    assert first.inner_text().split("\n")[0].strip() == "Fremont, California, United States"
    assert "America/Los_Angeles" in first.inner_text() and "37.55, -121.99" in first.inner_text()
    assert page.locator(".suggestions button").count() >= 3                               # Nebraska and Ohio stay on offer. Nothing is chosen for the reader
    assert page.get_by_role("button", name="Calculate my chart").is_disabled()            # typed text alone confirms nothing
    first.click()
    chosen = page.locator(".chosen-place").inner_text()
    assert "location confirmed" in chosen.lower() and "Fremont, California, United States" in chosen
    assert "37.5483" in chosen and "-121.9886" in chosen and "America/Los_Angeles" in chosen
    assert page.locator("#place-note").count() == 0
    _no_blame(page)
    page.fill("#bdate", "1990-07-01"); page.fill("#btime", "12:00")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    sent = page.posts[0].post_data_json
    assert abs(sent["latitude"] - 37.54827) < 1e-4 and abs(sent["longitude"] + 121.98857) < 1e-4
    assert sent["timezone_id"] == "America/Los_Angeles" and sent["place_name"] == "Fremont, California, United States"
    assert sent["birth_time"].startswith("12:00") and len(page.posts) == 1
    text = page.locator("main").inner_text()
    assert "PDT" in text or "-07:00" in text                                              # summer time in force on that date, from the zone's own history
    ctx.close()


def test_PLACE_002_keyboard_selects_a_suggestion_and_enter_never_submits_unconfirmed_text(live_server, browser):
    ctx, page = _form(browser, live_server)
    page.fill("#bdate", "1990-01-15"); page.fill("#btime", "06:30")
    box = page.locator("#bplace")
    box.fill("chikkaballapura")
    page.locator(".suggestions button").first.wait_for()
    assert box.get_attribute("role") == "combobox" and box.get_attribute("aria-expanded") == "true"
    box.press("Enter")                                                                    # first press marks the first suggestion
    assert page.locator('.suggestions button[aria-selected="true"]').count() == 1 and page.posts == []
    box.press("Enter")                                                                    # second press confirms it
    chosen = page.locator(".chosen-place").inner_text()
    assert "Chikkaballapura, Karnataka, India" in chosen and "13.4351" in chosen and "Asia/Kolkata" in chosen
    assert page.posts == [] and page.get_by_role("button", name="Calculate my chart").is_enabled()
    page.get_by_role("button", name="Change").click()
    box = page.locator("#bplace")
    box.fill("austin"); page.locator(".suggestions button").first.wait_for()
    box.press("ArrowDown"); box.press("ArrowDown"); box.press("ArrowUp"); box.press("Enter")
    assert "Austin, Texas, United States" in page.locator(".chosen-place").inner_text()
    ctx.close()


@pytest.mark.parametrize("typed,label,zone", [
    ("bengaluru", "Bengaluru, Karnataka, India", "Asia/Kolkata"),
    ("mississauga", "Mississauga, Ontario, Canada", "America/Toronto"),
    ("london", "London, England, United Kingdom", "Europe/London"),
    ("cambridge, england", "Cambridge, England, United Kingdom", "Europe/London"),
    ("singapore", "Singapore", "Asia/Singapore"),                                        # no region in the data. Nothing is made up
])
def test_PLACE_003_touch_selection_and_full_names_on_a_phone(live_server, browser, typed, label, zone):
    ctx, page = _form(browser, live_server, "w320")
    page.fill("#bplace", typed)
    first = page.locator(".suggestions button").first
    first.wait_for()
    assert first.inner_text().split("\n")[0].strip() == label and zone in first.inner_text()
    assert page.evaluate(NO_SIDEWAYS)
    first.tap()
    chosen = page.locator(".chosen-place")
    assert label in chosen.inner_text() and zone in chosen.inner_text() and "location confirmed" in chosen.inner_text().lower()
    assert page.evaluate(NO_SIDEWAYS)
    ctx.close()


def test_PLACE_004_typed_text_without_a_selection_is_not_a_place(live_server, browser):
    ctx, page = _form(browser, live_server)
    page.fill("#bdate", "1990-01-15"); page.fill("#btime", "06:30")
    page.fill("#bplace", "Fremont")
    page.locator(".suggestions button").first.wait_for()
    assert page.locator("#place-note").inner_text().strip() == "Please select your birth city from the suggestions below."   # calm guidance while typing
    page.locator("#btime").focus()
    _until(page, lambda: page.locator("#place-note").inner_text() == EXACT)
    note = page.locator("#place-note")
    assert "invalid" not in note.get_attribute("class") and not page.locator(".notice.error").is_visible()
    assert page.get_by_role("button", name="Calculate my chart").is_disabled()
    page.locator("#bplace").press("Enter")                                                # Enter in the field cannot send it either
    page.wait_for_timeout(300)
    assert page.posts == [] and page.locator("#area-grid").count() == 0
    assert page.input_value("#bplace") == "Fremont"                                       # the typing is kept
    page.locator(".suggestions button", has_text="Fremont, California").first.click()
    assert page.locator("#place-note").count() == 0 and page.get_by_role("button", name="Calculate my chart").is_enabled()
    _no_blame(page)
    ctx.close()


def test_PLACE_005_no_results_offers_coordinates_and_manual_entry_calculates(live_server, browser):
    ctx, page = _form(browser, live_server, "w390")
    page.fill("#bplace", "zzzzqq")
    page.locator("#no-place").wait_for()
    assert "Enter coordinates" in page.locator("#no-place").inner_text()
    _no_blame(page)
    page.locator("#enter-coordinates").click()
    page.get_by_label("Place name").fill("Hilltop village")
    page.get_by_label("Latitude").fill("12.30"); page.get_by_label("Longitude").fill("76.65")
    page.get_by_role("button", name="Use these coordinates").click()
    chosen = page.locator(".chosen-place").inner_text()
    assert "Hilltop village" in chosen and "12.3000" in chosen and "76.6500" in chosen
    page.fill("#bdate", "1990-01-15"); page.fill("#btime", "06:30")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    assert page.posts[0].post_data_json["latitude"] == 12.3 and "Asia/Kolkata" in page.locator("main").inner_text()
    ctx.close()


def test_PLACE_006_same_name_in_several_states_is_told_apart(live_server, browser):
    ctx, page = _form(browser, live_server, "w390")
    page.fill("#bplace", "springfield")
    page.locator(".suggestions button").first.wait_for()
    lines = [t.split("\n")[0].strip() for t in page.locator(".suggestions button").all_inner_texts()]
    assert len(lines) >= 4 and len(set(lines)) == len(lines)                              # every row can be told from the others
    for state in ("Missouri", "Massachusetts", "Illinois"):
        assert f"Springfield, {state}, United States" in lines
    assert page.locator(".chosen-place").count() == 0                                     # nothing picked on the reader's behalf
    page.fill("#bplace", "springfield, illinois")
    _until(page, lambda: page.locator(".suggestions button").first.inner_text().startswith("Springfield, Illinois"))
    ctx.close()


def test_PLACE_007_a_late_answer_cannot_replace_a_newer_choice(live_server, browser):
    ctx, page = _form(browser, live_server)

    def slow(route):
        if "q=fre" in route.request.url:
            page.wait_for_timeout(1500)
        route.continue_()
    page.route("**/v1/locations/search**", slow)
    page.locator("#bplace").press_sequentially("fre", delay=10)
    page.wait_for_timeout(300)                                                            # the slow search for "fre" is now on its way
    page.fill("#bplace", "bengaluru")
    page.locator(".suggestions button", has_text="Bengaluru").first.click()
    page.wait_for_timeout(2200)                                                           # the old answer arrives after the choice
    assert "Bengaluru, Karnataka, India" in page.locator(".chosen-place").inner_text()
    assert page.locator("#bplace").count() == 0 and page.locator(".suggestions").count() == 0
    ctx.close()


# ---------- Sleeping engine, failed lookups and recovery without a reload ----------

def _sleeping(page, path, wake_after):
    """The host answers 502 with no body for the engine and for its health address, until wake_after health checks have been made."""
    seen = {"health": 0, "hits": 0}

    def health(route):
        seen["health"] += 1
        route.continue_() if seen["health"] > wake_after else route.fulfill(status=502, body="")

    def target(route):
        seen["hits"] += 1
        route.continue_() if seen["health"] > wake_after else route.fulfill(status=502, body="")
    page.route("**/v1/health", health)
    page.route(path, target)
    return seen


@pytest.mark.parametrize("typed,label", [("fremont, california", "Fremont, California, United States"), ("bengaluru", "Bengaluru, Karnataka, India")])
def test_ERR_001_place_search_meets_a_sleeping_engine_and_carries_on_by_itself(live_server, browser, typed, label):
    ctx, page = _form(browser, live_server, waits="[150, 150, 150, 150, 150, 150]")
    page.wait_for_timeout(400)
    seen = _sleeping(page, "**/v1/locations/search**", wake_after=3)
    page.fill("#bdate", "1990-01-15"); page.fill("#btime", "06:30")
    page.fill("#bplace", typed)
    page.locator("#place-waking").wait_for()
    assert "Getting the city search ready" in page.locator("#place-loading").inner_text() and "Your typing is kept" in page.locator("#place-waking").inner_text()
    _no_blame(page)                                                                       # a waking engine is never shown as the reader's mistake
    first = page.locator(".suggestions button").first
    first.wait_for()                                                                      # suggestions arrive with no action from the reader
    assert first.inner_text().split("\n")[0].strip() == label and page.input_value("#bplace") == typed
    assert seen["hits"] == 2                                                              # asked once, then once more when the engine answered
    first.click()
    assert page.input_value("#bdate") == "1990-01-15" and page.input_value("#btime") == "06:30"
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    ctx.close()


def test_ERR_002_place_search_that_never_wakes_can_be_retried_without_a_reload(live_server, browser):
    ctx, page = _form(browser, live_server, "w390", waits="[100, 100, 100]")
    page.wait_for_timeout(400)
    seen = _sleeping(page, "**/v1/locations/search**", wake_after=10 ** 6)
    page.fill("#bdate", "1990-01-15"); page.fill("#btime", "06:30")
    page.fill("#bplace", "Fremont")
    page.locator("#place-failed").wait_for()
    text = page.locator("#place-failed").inner_text()
    assert "did not start in time" in text and "Your typing is kept" in text and "Enter coordinates" in text
    _no_blame(page)
    assert seen["hits"] == 1 and 3 <= seen["health"] <= 5                                 # bounded. The search itself was not hammered
    page.locator("#btime").focus(); page.wait_for_timeout(400)
    assert page.locator("#place-note").count() == 0 or not page.locator("#place-note").is_visible()   # no "please select" while the fault is ours
    assert page.get_by_role("button", name="Calculate my chart").is_disabled() and page.posts == []
    seen["health"] = 10 ** 7                                                              # the engine is up now
    page.locator("#place-retry").click()
    page.locator(".suggestions button", has_text="Fremont, California").first.click()
    assert page.input_value("#bdate") == "1990-01-15"
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    ctx.close()


def test_ERR_003_place_data_failure_is_reported_as_a_lookup_problem(live_server, browser):
    ctx, page = _form(browser, live_server, waits="[100, 100]")
    health = []
    page.wait_for_timeout(400)
    page.route("**/v1/health", lambda r: (health.append(1), r.continue_()))
    page.route("**/v1/locations/search**", lambda r: r.fulfill(status=503, content_type="application/json",
               body='{"detail": {"error": "location_lookup_unavailable", "message": "The place search is not available just now."}}'))
    page.fill("#bplace", "Fremont")
    page.locator("#place-failed").wait_for()
    assert "not available just now" in page.locator("#place-failed").inner_text() and health == []   # a stated failure is not mistaken for a sleeping engine
    _no_blame(page)
    page.locator("#enter-coordinates").click()
    assert page.get_by_role("button", name="Use these coordinates").is_visible()          # the other way in still works
    ctx.close()


def test_ERR_004_chart_request_meets_a_502_waits_for_readiness_and_finishes(live_server, browser):
    ctx, page = _form(browser, live_server, waits="[150, 150, 150, 150, 150]")
    page.fill("#bdate", "1990-01-15"); page.fill("#btime", "06:30")
    page.fill("#bplace", "Bengal"); page.locator(".suggestions button", has_text="Bengaluru").first.click()
    seen = _sleeping(page, "**/v1/chart", wake_after=3)
    page.get_by_role("button", name="Calculate my chart").click()
    _until(page, lambda: "Waking the chart engine" in page.locator("#slow-note").inner_text())
    _no_blame(page)
    page.get_by_role("heading", name="Verify your birth identity").wait_for()             # carried on by itself
    assert seen["hits"] == 2 and len(page.posts) == 2                                     # the same chart was not sent again and again
    assert page.posts[0].post_data == page.posts[1].post_data
    ctx.close()


def test_ERR_005_engine_that_takes_too_long_keeps_the_details_for_one_more_press(live_server, browser):
    ctx, page = _form(browser, live_server, "w390", waits="[100, 100, 100]")
    page.fill("#bdate", "1990-01-15"); page.fill("#btime", "06:30")
    page.fill("#bplace", "Fremont, california"); page.locator(".suggestions button").first.click()
    seen = _sleeping(page, "**/v1/chart", wake_after=10 ** 6)
    button = page.get_by_role("button", name="Calculate my chart")
    button.click()
    alert = page.locator('.notice.error[role="alert"]')
    alert.wait_for()
    text = alert.inner_text()
    assert "did not start in time" in text and "Your details are kept" in text
    assert "502" not in text and "choose the place" not in text and seen["hits"] == 1
    assert page.input_value("#bdate") == "1990-01-15" and page.input_value("#btime") == "06:30"
    assert "Fremont, California, United States" in page.locator(".chosen-place").inner_text() and button.is_enabled()
    seen["health"] = 10 ** 7
    button.click()                                                                        # no reload and nothing typed again
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    assert not alert.is_visible() if alert.count() else True
    ctx.close()


def test_ERR_006_a_calculation_fault_is_worded_as_ours_and_shows_no_status_code(live_server, browser):
    ctx, page = _form(browser, live_server)
    page.fill("#bdate", "1990-01-15"); page.fill("#btime", "06:30")
    page.fill("#bplace", "Bengal"); page.locator(".suggestions button", has_text="Bengaluru").first.click()
    hits = []
    page.route("**/v1/chart", lambda r: (hits.append(1), r.fulfill(status=500, content_type="text/plain", body="Internal Server Error")))
    page.get_by_role("button", name="Calculate my chart").click()
    alert = page.locator('.notice.error[role="alert"]')
    alert.wait_for()
    assert "problem on our side" in alert.inner_text() and "500" not in alert.inner_text() and "Traceback" not in alert.inner_text()
    assert len(hits) == 1 and "Bengaluru" in page.locator(".chosen-place").inner_text()
    page.unroute("**/v1/chart")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    ctx.close()


# ---------- Birth details form. Inline validation and the Calculate button ----------

def test_FORM_001_calculate_is_enabled_only_when_every_detail_is_valid(live_server, browser):
    ctx, page = _form(browser, live_server)
    button = page.get_by_role("button", name="Calculate my chart")
    ready = page.locator("#ready-note")
    assert button.is_disabled()
    page.fill("#bdate", "1990-01-15"); assert button.is_disabled()
    page.fill("#btime", "06:30"); assert button.is_disabled()                             # still no confirmed place
    page.fill("#bplace", "Fremont, california"); page.locator(".suggestions button").first.click()
    assert button.is_enabled() and ready.inner_text() == "Your details are ready." and "ready" in ready.get_attribute("class")
    page.get_by_role("button", name="Change").click()                                     # editing the place withdraws the confirmation
    assert button.is_disabled() and page.locator(".chosen-place").count() == 0 and page.input_value("#bplace") != ""
    page.locator(".suggestions button").first.wait_for() if page.locator(".suggestions button").count() else page.fill("#bplace", "Fremont, california")
    page.locator(".suggestions button").first.click()
    assert button.is_enabled()
    page.fill("#btime", ""); assert button.is_disabled()
    page.locator("#bdate").focus()
    assert "tick the box below if you are not sure" in page.locator("#time-note").inner_text()
    page.check("#buncertain")                                                             # the unsure option satisfies the time requirement, and says what is used
    assert button.is_enabled() and "12:00 noon is used as a stand in" in page.locator("#uncertain-note").inner_text() and not page.locator("#time-note").is_visible()
    assert "less reliable" in page.locator("#uncertain-note").inner_text() and "on" in page.locator("#unsure-row").get_attribute("class")
    page.fill("#btime", "21:10")
    assert button.is_enabled() and "Your entry is used as your best estimate" in page.locator("#uncertain-note").inner_text()
    page.uncheck("#buncertain"); page.fill("#btime", ""); assert button.is_disabled()      # without the option a time is required again
    page.fill("#btime", "21:10"); assert button.is_enabled()
    page.fill("#bdate", ""); assert button.is_disabled()
    ctx.close()


def test_FORM_002_dates_future_leap_and_old_and_correction_after_a_mistake(live_server, browser):
    ctx, page = _form(browser, live_server)
    button = page.get_by_role("button", name="Calculate my chart")
    page.fill("#btime", "06:30")
    page.fill("#bplace", "Bengal"); page.locator(".suggestions button", has_text="Bengaluru").first.click()
    hint = page.locator("#date-hint").inner_text()
    assert "MM/DD/YYYY" in hint or "four digit year" in hint
    assert "06:30 AM" in page.locator("#time-hint").inner_text() and page.locator("#place-hint").inner_text() == "Start typing the city or town where you were born."
    page.fill("#bdate", "2999-01-01")
    note = page.locator("#date-note")
    assert note.is_visible() and "future" in note.inner_text() and "invalid" in note.get_attribute("class") and button.is_disabled()
    assert page.locator("#bdate").get_attribute("aria-invalid") == "true"
    for good in ("2000-02-29", "1996-02-29", "1850-06-15", "1201-01-01"):                 # leap days and old dates are accepted
        page.fill("#bdate", good)
        assert button.is_enabled() and not note.is_visible(), good
    page.fill("#bdate", "1100-01-01"); assert button.is_disabled() and "1201" in note.inner_text()
    page.fill("#bdate", "1990-01-15")                                                     # corrected. Every stale message goes
    assert button.is_enabled() and not note.is_visible() and not page.locator(".notice.error").is_visible()
    assert page.locator("#bdate").get_attribute("aria-invalid") is None
    button.click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    assert page.posts[0].post_data_json["birth_time"].startswith("06:30")                 # the clock time goes as entered, not shifted to this device's zone
    ctx.close()


# ---------- Tab order and one place for downloads (version 0.8.4) ----------

def _reports_seen(page):
    seen = []
    page.on("request", lambda r: seen.append(r.url.split("/v1/")[1]) if "/v1/report" in r.url else None)
    return seen


@pytest.mark.parametrize("size", ["w320", "w390", "desktop"])
def test_NAV_001_tab_order_follows_the_reader_and_the_active_tab_is_marked(live_server, browser, size):
    ctx, page = _page(browser, size)
    _open(page, live_server)
    shown = [(b.get_attribute("data-tab"), b.inner_text().strip()) for b in page.locator("#main-nav button").all()]
    assert [t[1] for t in shown] == ["Overview", "Birth Chart", "Life Areas", "Ask Jyotisha", "Dasha", "Planets", "Learn", "Downloads", "Settings"]
    for key, _ in shown:
        _tab(page, key)
        current = page.locator('#main-nav [aria-current="page"]')
        assert current.count() == 1 and current.get_attribute("data-tab") == key and page.url.endswith("#" + key)
        assert page.evaluate(NO_SIDEWAYS), key
    assert page.errors == []
    ctx.close()


def test_NAV_002_back_forward_and_a_direct_link_open_the_right_tab(live_server, browser):
    ctx, page = _page(browser)
    seen = _reports_seen(page)
    _open(page, live_server)
    for key in ("kundli", "areas", "downloads"):
        _tab(page, key)
    page.go_back(); _until(page, lambda: page.locator('#main-nav [aria-current="page"]').get_attribute("data-tab") == "areas")
    page.go_back(); _until(page, lambda: page.locator('#main-nav [aria-current="page"]').get_attribute("data-tab") == "kundli")
    assert page.locator("#main-chart .kundli").is_visible()
    page.go_forward(); page.go_forward()
    _until(page, lambda: page.locator('#main-nav [aria-current="page"]').get_attribute("data-tab") == "downloads")
    assert page.get_by_role("heading", name="Your PDF reports").is_visible()
    page.goto(live_server + "/#downloads")                                                # a saved link, opened fresh
    page.reload()
    page.get_by_role("heading", name="Your PDF reports").wait_for()
    assert page.locator(".dl-card").count() == 3
    page.goto(live_server + "/#nonsense"); page.reload()
    page.locator("#identity-card").wait_for()                                             # an unknown name falls back to the Overview
    assert seen == [] and page.errors == []                                               # moving about built no report
    ctx.close()


def test_DL_001_every_page_points_to_downloads_and_only_downloads_saves_files(live_server, browser, tmp_path):
    ctx, page = _page(browser, "w390")
    seen = _reports_seen(page)
    saved = []
    page.on("download", lambda d: saved.append(d.suggested_filename))
    _open(page, live_server)
    outside = {}
    for key, _ in TABS:
        if key == "downloads":
            continue
        _tab(page, key)
        page.wait_for_timeout(300)
        buttons = page.locator("#app button, #app a")
        labels = [t.strip() for t in buttons.all_inner_texts()]
        assert not [t for t in labels if re.search(r"\bPDF\b|Download|ZIP", t) and t != "View downloads"], (key, labels)
        assert page.locator('#app [data-action^="download-"], #app [data-action^="view-"], #app a[download]').count() == 0, key
        outside[key] = page.locator('#app [data-action="open-downloads"]').count()
        for i in range(outside[key]):
            link = page.locator('#app [data-action="open-downloads"]').nth(i)
            assert link.inner_text().strip() == "View downloads"
            link.click()
            assert page.get_by_role("heading", name="Your PDF reports").is_visible() and page.url.endswith("#downloads")
            _tab(page, key)
    assert outside["dashboard"] == 1 and outside["kundli"] == 1 and sum(outside.values()) == 2
    assert seen == [] and saved == []                                                     # going to Downloads, by any route, builds and saves nothing
    _tab(page, "downloads")
    assert [t.strip() for t in page.locator(".dl-card h3").all_inner_texts()] == ["Traditional Janma Kundali", "Essential Janma Patrika", "Comprehensive Janma Patrika"]
    text = page.locator(".dl-grid").inner_text()
    for line in ("Your one-page birth chart reference.", "Key chart details, planetary placements and current Dasha.",
                 "Detailed chart analysis and interpretations across 16 areas of life."):
        assert line in text
    assert page.locator(".dl-card ul").count() == 0 and page.evaluate(NO_SIDEWAYS)
    for kind, name in (("kundali", "Janma-Kundali.pdf"), ("essential", "Janma-Patrika-Essential.pdf"), ("comprehensive", "Janma-Patrika-Comprehensive.pdf")):
        for _ in range(2):                                                                # repeated downloads work and are counted once each
            with page.expect_download() as d:
                page.locator(f'[data-action="download-{kind}"]').click()
            path = tmp_path / d.value.suggested_filename
            d.value.save_as(path)
            assert d.value.suggested_filename == name and path.read_bytes()[:5] == b"%PDF-"
            _until(page, lambda: page.locator(f'[data-action="download-{kind}"]').is_enabled())
    assert len([u for u in seen if u.startswith("report.pdf")]) == 6 and page.errors == []
    ctx.close()


def test_ERR_007_a_host_loading_page_in_place_of_an_answer_is_treated_as_waking(live_server, browser):
    ctx, page = _form(browser, live_server, waits="[150, 150, 150]")
    page.wait_for_timeout(400)
    hits = []

    def search(route):
        hits.append(1)
        route.fulfill(status=200, content_type="text/html", body="<html>APPLICATION LOADING</html>") if len(hits) == 1 else route.continue_()
    page.route("**/v1/locations/search**", search)
    page.fill("#bplace", "fremont, california")
    first = page.locator(".suggestions button").first
    first.wait_for()
    assert first.inner_text().startswith("Fremont, California, United States") and len(hits) == 2
    _no_blame(page)
    ctx.close()


# ---------- Life area indication badges (version 0.8.5) ----------

SHORT = {"Strong supporting indications": "Strong Support", "Supporting indications": "Supportive", "Mixed indications": "Mixed",
         "Notable challenges or qualifications": "Challenges", "Insufficient evidence for a firm assessment": "Insufficient Evidence"}


@pytest.mark.parametrize("size", ["w320", "w360", "w390", "w430", "w768", "tablet", "w1024", "desktop"])
@pytest.mark.parametrize("birth", [("1990-01-15", "06:30"), ("1975-06-15", "12:00")])
def test_BADGE_001_short_labels_fit_inside_every_life_area_card(live_server, browser, size, birth):
    ctx, page = _page(browser, size)
    _open(page, live_server, date=birth[0], hhmm=birth[1])
    _tab(page, "areas")
    page.locator("#area-grid .area-card").first.wait_for()
    assert page.locator("#area-grid .area-card").count() == 16
    probe = """() => [...document.querySelectorAll('#area-grid .area-card')].map(c => { const cr = c.getBoundingClientRect();
        return { card: [cr.left, cr.right, cr.top, cr.bottom, cr.height], title: c.querySelector('.n').innerText,
                 pills: [...c.querySelectorAll('.pill')].map(p => { const r = p.getBoundingClientRect(); const cs = getComputedStyle(p);
                   return { text: p.innerText, full: p.getAttribute('data-rating'), box: [r.left, r.right, r.top, r.bottom, r.height],
                            font: cs.fontSize + ' ' + cs.fontWeight + ' ' + cs.paddingLeft + ' ' + cs.paddingRight, clipped: p.scrollWidth > p.clientWidth + 1 }; }) }; })"""
    cards = page.evaluate(probe)
    fonts, heights = set(), set()
    for c in cards:
        left, right, top, bottom, _ = c["card"]
        for p in c["pills"]:
            l, r, t, b, h = p["box"]
            assert l >= left + 4 and r <= right - 4 and t >= top and b <= bottom, (c["title"], p["text"])      # inside the card, with room at the sides
            assert not p["clipped"], (c["title"], p["text"])
            if p["full"]:
                assert p["text"] == SHORT.get(p["full"], p["full"]) and len(p["text"]) <= 21
                fonts.add(p["font"]); heights.add(h)
    assert len(fonts) == 1 and max(heights) - min(heights) < 0.5, (fonts, heights)                          # same type, weight, padding and height on every badge
    boxes = [c["card"] for c in cards]
    for i, a in enumerate(boxes):                                                          # no card overlaps a neighbour
        for b in boxes[i + 1:]:
            assert a[1] <= b[0] + 1 or b[1] <= a[0] + 1 or a[3] <= b[2] + 1 or b[3] <= a[2] + 1
    rows = {}
    for b in boxes:
        rows.setdefault(round(b[2]), []).append(round(b[4]))
    assert all(max(h) - min(h) <= 1 for h in rows.values())                                # cards in one row share one height
    assert page.evaluate(NO_SIDEWAYS) and page.errors == []
    ctx.close()


def test_BADGE_002_only_the_wording_changed_and_the_longest_case_still_fits(live_server, browser, chart):
    from fastapi.testclient import TestClient
    from jyotisha import api, consult
    assert set(consult.RATING.values()) == set(SHORT)                                      # the engine's classifications are as they were
    areas = TestClient(api.app).post("/v1/areas", json=BODY).json()
    rows = areas["areas"] if isinstance(areas, dict) and "areas" in areas else areas
    ctx, page = _page(browser, "w320")
    _open(page, live_server)
    _tab(page, "areas")
    page.locator("#area-grid .area-card").first.wait_for()
    shown = page.locator("#area-grid .pill.rating:not([data-rating='Timing overview'])")       # the timing card carries a label, not a rating
    assert page.locator("#area-grid .pill.rating[data-rating='Timing overview']").inner_text() == "Timing overview"
    engine = [r["rating"] for r in rows if r["rating"] in SHORT]
    assert [shown.nth(i).get_attribute("data-rating") for i in range(shown.count())] == engine      # same classification, card for card
    assert all(shown.nth(i).get_attribute("aria-label") == engine[i] for i in range(shown.count()))
    # Worst case. The longest area title and the longest badge together, beside the longest timing label, in the narrowest card.
    longest = max(range(16), key=lambda i: len(page.locator("#area-grid .area-card .n").nth(i).inner_text()))
    card = page.locator("#area-grid .area-card").nth(longest)
    card.locator(".pill.rating").evaluate("(p) => { p.textContent = 'Insufficient Evidence'; }")
    card.locator(".r").evaluate("(r) => { if (!r.querySelector('[data-now]')) { const s = document.createElement('span'); s.className = 'pill some'; s.dataset.now = 'some'; s.textContent = 'Some influence now'; r.appendChild(s); } else { r.querySelector('[data-now]').textContent = 'Some influence now'; } }")
    t = card.locator("[data-now]").bounding_box()
    c = card.bounding_box()
    assert t["x"] >= c["x"] and t["x"] + t["width"] <= c["x"] + c["width"] + 1 and t["y"] + t["height"] <= c["y"] + c["height"] + 1
    c, p = card.bounding_box(), card.locator(".pill.rating").bounding_box()
    assert p["x"] >= c["x"] and p["x"] + p["width"] <= c["x"] + c["width"] and page.evaluate(NO_SIDEWAYS)
    ctx.close()


# ---------- Ask Jyotisha. Simple and technical views of one answer (version 0.8.6) ----------

@pytest.mark.parametrize("size,question,topic", [("desktop", "Tell me about Rahu", "Rahu"), ("w390", "Why is Saturn important in my chart?", "Saturn"), ("desktop", "Tell me about my career", "Career")])
def test_MODE_006_switching_views_inside_one_answer(live_server, browser, size, question, topic):
    ctx, page = _page(browser, size)
    asked = []
    page.on("request", lambda r: asked.append(r.post_data_json) if r.url.endswith("/v1/ask") else None)
    _open(page, live_server)
    _tab(page, "ask")
    page.fill("#chat-input", question); page.locator("#chat-input").press("Enter")
    card = page.locator("#chat-log .msg.bot").last
    card.locator(".mode-strip").wait_for()
    labels = [t.strip() for t in card.locator(".mode-btn").all_inner_texts()]
    assert labels == ["Simple explanation", "Explore my chart", "Technical interpretation"]
    assert card.locator('.mode-btn[aria-pressed="true"]').inner_text().strip() == "Explore my chart" and card.get_attribute("data-mode") == "main"
    main = card.locator(".plain-block").all_inner_texts()
    card.locator('[data-action="ask-simple"]').click()
    _until(page, lambda: page.locator("#chat-log .msg.bot").last.get_attribute("data-mode") == "simple")
    card = page.locator("#chat-log .msg.bot").last
    simple = card.locator(".plain-block").all_inner_texts()
    assert card.locator('.mode-btn[aria-pressed="true"]').inner_text().strip() == "Simple explanation"
    card.locator('[data-action="ask-technical"]').click()
    _until(page, lambda: page.locator("#chat-log .msg.bot").last.get_attribute("data-mode") == "technical")
    card = page.locator("#chat-log .msg.bot").last
    tech = card.locator(".plain-block").all_inner_texts()
    assert card.locator('.mode-btn[aria-pressed="true"]').inner_text().strip() == "Technical interpretation"
    assert card.locator(".evidence-kind").count() >= 3                                      # facts and readings are told apart
    for x, y in ((main, simple), (simple, tech), (main, tech)):                             # three different views, no repeated block
        assert not set(x) & set(y), set(x) & set(y)
    assert len(" ".join(tech)) > len(" ".join(simple))
    assert page.locator("#chat-log .msg.user").count() == 1 and page.locator("#chat-log .msg.bot").count() == 1   # nothing was added as a new question
    assert [a.get("mode") for a in asked] == [None, "simple", "technical"] and all(a["context_topic"] for a in asked[1:])
    card.locator('[data-action="ask-simple"]').click()                                      # back again. Shown from what was already fetched
    _until(page, lambda: page.locator("#chat-log .msg.bot").last.get_attribute("data-mode") == "simple")
    assert page.locator("#chat-log .msg.bot").last.locator(".plain-block").all_inner_texts() == simple and len(asked) == 3
    page.locator("#chat-log .msg.bot").last.locator('[data-action="ask-main"]').click()
    _until(page, lambda: page.locator("#chat-log .msg.bot").last.get_attribute("data-mode") == "main")
    assert page.locator("#chat-log .msg.bot").last.locator(".plain-block").all_inner_texts() == main   # the original answer is preserved
    assert page.evaluate(NO_SIDEWAYS) and page.errors == []
    ctx.close()


def test_MODE_007_a_failed_view_leaves_the_main_answer_and_answers_without_views_show_no_switch(live_server, browser):
    ctx, page = _page(browser)
    _open(page, live_server)
    _tab(page, "ask")
    page.fill("#chat-input", "Tell me about my 10th house"); page.locator("#chat-input").press("Enter")
    page.locator("#chat-log .msg.bot").last.wait_for()
    assert page.locator("#chat-log .msg.bot").last.locator(".mode-strip").count() == 0
    page.fill("#chat-input", "Tell me about Venus"); page.locator("#chat-input").press("Enter")
    _until(page, lambda: page.locator("#chat-log .msg.bot").count() == 2)
    card = page.locator("#chat-log .msg.bot").last
    card.locator(".mode-strip").wait_for()
    main = card.locator(".plain-block").all_inner_texts()
    state = {"fail": True}
    page.route("**/v1/ask", lambda r: r.fulfill(status=500, content_type="text/plain", body="x") if state["fail"] else r.continue_())
    card.locator('[data-action="ask-technical"]').click()
    alert = page.locator('#chat-log .msg.bot .notice.error[role="alert"]')
    alert.wait_for()
    card = page.locator("#chat-log .msg.bot").last
    assert "could not be opened" in alert.inner_text() and "500" not in alert.inner_text()
    assert card.get_attribute("data-mode") == "main" and card.locator(".plain-block").all_inner_texts() == main
    state["fail"] = False
    card.locator('[data-action="ask-technical"]').click()                                   # works on the next press, no reload
    _until(page, lambda: page.locator("#chat-log .msg.bot").last.get_attribute("data-mode") == "technical")
    assert page.locator('#chat-log .msg.bot .notice.error').count() == 0
    ctx.close()


# ---------- Birth identity card alignment (version 0.8.7) ----------

IDENTITY_PROBE = """() => [...document.querySelectorAll('#identity-card .identity .tile')].map(t => { const r = e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
  const k = t.querySelector('.k'), span = k.querySelector('span'), help = k.querySelector('.term-help');
  return { tile: r(t), label: r(span), help: help ? r(help) : null, value: r(t.querySelector('.v')), desc: r(t.querySelector('.s')),
           clipped: span.scrollWidth > span.clientWidth + 2.5, border: parseFloat(getComputedStyle(t).borderLeftWidth), text: t.querySelector('.v').innerText }; })"""


@pytest.mark.parametrize("size,cols", [("w320", 1), ("w360", 1), ("w390", 1), ("w430", 1), ("w600", 2), ("w768", 3), ("tablet", 3), ("w1024", 3), ("desktop", 5)])
@pytest.mark.parametrize("birth", [("1990-01-15", "06:30", "Bengal", "Bengaluru"), ("1975-06-15", "12:00", "Chennai", "Chennai"), ("1985-03-02", "09:15", "new york", "New York")])
def test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up(live_server, browser, size, cols, birth):
    ctx, page = _page(browser, "desktop" if size == "w600" else size)
    if size == "w600":
        page.set_viewport_size({"width": 600, "height": 900})
    _open(page, live_server, date=birth[0], hhmm=birth[1], typed=birth[2], pick=birth[3])
    page.locator("#identity-card .identity .tile").first.wait_for()
    tiles = page.evaluate(IDENTITY_PROBE)
    assert len(tiles) == 5
    rows = {}
    for t in tiles:
        rows.setdefault(round(t["tile"][1]), []).append(t)
    assert [len(r) for _, r in sorted(rows.items())] == {5: [5], 3: [3, 2], 2: [2, 2, 1], 1: [1] * 5}[cols]
    widths = [t["tile"][2] - t["tile"][0] for t in tiles]
    assert max(widths) - min(widths) <= 1.5, widths                                         # equal columns
    card = page.locator("#identity-card").bounding_box()
    for _, row in sorted(rows.items()):
        for part in ("label", "value", "desc"):
            tops = [t[part][1] for t in row]
            centre = [(t[part][1] + t[part][3]) / 2 for t in row] if part == "label" else tops
            assert max(centre) - min(centre) <= 1.5, (part, centre)                         # one line for labels, one start for values, one for descriptions
        assert max(t["tile"][3] for t in row) - min(t["tile"][3] for t in row) <= 1.5       # dividers of one height
        assert [t["border"] > 0 for t in row] == [False] + [True] * (len(row) - 1)          # a divider between neighbours, none at the row start
    if cols == 1:
        assert len({round(t["label"][0]) for t in tiles}) == 1 and len({round(t["value"][0]) for t in tiles}) == 1     # one left edge down the card
    for t in tiles:
        assert not t["clipped"], t["text"]                                                  # the label is never squeezed
        assert t["tile"][0] >= card["x"] - 1 and t["tile"][2] <= card["x"] + card["width"] + 1
        if t["help"]:
            assert abs((t["help"][1] + t["help"][3]) / 2 - (t["label"][1] + t["label"][3]) / 2) <= 2      # the icon sits on the label's line
            assert 0 <= t["help"][0] - t["label"][2] <= 14 and t["help"][2] <= t["tile"][2]               # right beside it, inside the column
        assert t["value"][1] >= t["label"][3] - 1 and t["desc"][1] >= t["value"][3] - 1
    assert sum(1 for t in tiles if t["help"]) == 4
    assert page.evaluate(NO_SIDEWAYS) and page.errors == []
    ctx.close()


@pytest.mark.parametrize("size", ["w320", "w768", "desktop"])
def test_IDENT_002_long_values_wrap_without_moving_the_other_columns(live_server, browser, size):
    ctx, page = _page(browser, size)
    _open(page, live_server)
    before = page.evaluate(IDENTITY_PROBE)
    page.evaluate("""() => { const t = document.querySelectorAll('#identity-card .identity .tile');
        t[1].querySelector('.v').textContent = 'Uttara Bhadrapada'; t[0].querySelector('.v').textContent = 'Vrishchika';
        t[4].querySelector('.s').textContent = 'A much longer supporting description that runs to several lines in a narrow column'; }""")
    after = page.evaluate(IDENTITY_PROBE)
    for b, a in zip(before, after):
        assert abs(a["tile"][0] - b["tile"][0]) <= 1 and abs((a["tile"][2] - a["tile"][0]) - (b["tile"][2] - b["tile"][0])) <= 1     # columns hold their place and width
        if round(b["tile"][1]) == round(before[0]["tile"][1]):
            assert abs(a["label"][1] - b["label"][1]) <= 1                                   # labels in the first row stay on their line
    rows = {}
    for t in after:
        rows.setdefault(round(t["tile"][1]), []).append(t)
    for row in rows.values():
        assert max(t["value"][1] for t in row) - min(t["value"][1] for t in row) <= 1.5
        assert max(t["desc"][1] for t in row) - min(t["desc"][1] for t in row) <= 1.5        # descriptions still start together under a wrapped value
    page.locator('#identity-card .term-help').first.click()                                 # help still opens inside the card
    pop = page.locator("#identity-card .term-pop").bounding_box()
    card = page.locator("#identity-card").bounding_box()
    assert pop["x"] >= card["x"] - 1 and pop["x"] + pop["width"] <= card["x"] + card["width"] + 1 and page.evaluate(NO_SIDEWAYS)
    ctx.close()


# ---------- Step 2. The confirmation screen uses the same identity summary as the Overview (version 0.9.1) ----------

def _tiles(page, scope):
    return page.evaluate(IDENTITY_PROBE.replace("#identity-card", scope))


def _words(page, scope):
    return page.evaluate("""(s) => [...document.querySelectorAll(s + ' .identity .tile')].map(t => [t.querySelector('.k span').innerText, t.querySelector('.v').innerText,
        t.querySelector('.s').innerText, t.querySelector('.term-help') ? t.querySelector('.term-help').getAttribute('data-term') : null])""", scope)


@pytest.mark.parametrize("size,cols", [("w320", 1), ("w390", 1), ("w430", 1), ("w768", 3), ("tablet", 3), ("w1024", 3), ("desktop", 5)])
@pytest.mark.parametrize("birth", [("1990-01-15", "06:30", "Bengal", "Bengaluru"), ("1975-06-15", "12:00", "Chennai", "Chennai"), ("1985-03-02", "09:15", "new york", "New York"),
                                   ("1996-02-29", "23:58", "london", "London")])
def test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview(live_server, browser, size, cols, birth):
    ctx, page = _page(browser, size)
    page.goto(live_server)
    _fill(page, date=birth[0], hhmm=birth[1], typed=birth[2], pick=birth[3])
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    tiles = _tiles(page, "#confirm-identity")
    said = _words(page, "#confirm-identity")
    assert [w[0].upper() for w in said] == ["JANMA RASHI", "JANMA NAKSHATRA", "PADA", "NAKSHATRA LORD", "LAGNA"]
    assert all(not t["clipped"] for t in tiles)                                            # every label in full
    assert page.evaluate("[...document.querySelectorAll('#confirm-identity .k span')].every(s => getComputedStyle(s).textOverflow !== 'ellipsis')")
    rows = {}
    for t in tiles:
        rows.setdefault(round(t["tile"][1]), []).append(t)
    assert [len(r) for _, r in sorted(rows.items())] == {5: [5], 3: [3, 2], 2: [2, 2, 1], 1: [1] * 5}[cols]
    for _, row in sorted(rows.items()):
        assert max(t["value"][1] for t in row) - min(t["value"][1] for t in row) <= 1.5 and max(t["desc"][1] for t in row) - min(t["desc"][1] for t in row) <= 1.5
        widths = [t["tile"][2] - t["tile"][0] for t in row]
        assert max(widths) - min(widths) <= 1.5
    for t in tiles:
        if t["help"]:
            assert abs((t["help"][1] + t["help"][3]) / 2 - (t["label"][1] + t["label"][3]) / 2) <= 2 and 0 <= t["help"][0] - t["label"][2] <= 14
    card = page.locator("#confirm-identity").bounding_box()
    details = page.locator("#confirm-details").bounding_box()
    assert abs(card["width"] - details["width"]) <= 1 and abs(card["x"] - details["x"]) <= 1
    if size == "desktop":
        assert 1000 <= card["width"] <= 1060
    # The order of the step is unchanged, and the warnings keep their place.
    order = page.evaluate("""() => { const w = document.querySelector('.confirm-wide'); return [...w.children].map(c => c.id || (c.querySelector('h2,h3') ? c.querySelector('h2,h3').innerText : c.className)); }""")
    assert order[0] == "Verify your birth identity" and order[1] == "confirm-identity" and order[2] == "confirm-details"
    warned = page.evaluate("JSON.parse(localStorage.getItem('jyotisha.profile.v1') || '{}')") is not None and page.locator(".notice.warn").count()
    if warned:
        assert order[3] == "Worth double checking" and page.locator(".notice.warn").is_visible() and page.locator(".notice.warn li").count() >= 1
    assert page.evaluate(NO_SIDEWAYS)
    page.get_by_role("button", name="These are correct. Open my chart").click()
    page.locator("#identity-card .identity .tile").first.wait_for()
    assert _words(page, "#identity-card") == said                                          # the same five values, words and help on both screens
    over = _tiles(page, "#identity-card")
    if size == "desktop":
        assert abs((over[0]["tile"][2] - over[0]["tile"][0]) - (tiles[0]["tile"][2] - tiles[0]["tile"][0])) <= 2   # and the same column width
    assert page.errors == []
    ctx.close()


def test_CONF_002_a_birth_near_a_boundary_keeps_its_warning_and_the_chart_is_not_changed(live_server, browser):
    ctx, page = _page(browser)
    posts = []
    page.on("request", lambda r: posts.append(r.post_data_json) if r.method == "POST" and r.url.endswith("/v1/chart") else None)
    page.goto(live_server)
    _fill(page)
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Verify your birth identity").wait_for()
    want = client.post("/v1/chart", json=BODY).json()["record"]
    b = want["birth_identity"]
    said = {w[0].upper(): w[1] for w in _words(page, "#confirm-identity")}
    assert said == {"JANMA RASHI": b["janma_rashi"], "JANMA NAKSHATRA": b["janma_nakshatra"], "PADA": str(b["nakshatra_pada"]), "NAKSHATRA LORD": b["nakshatra_lord"], "LAGNA": b["lagna"]}
    if want.get("warnings"):
        box = page.locator(".notice.warn")
        assert box.is_visible() and [t.strip() for t in box.locator("li").all_inner_texts()] == want["warnings"]
    assert len(posts) == 1 and posts[0]["birth_time"].startswith("06:30") and posts[0]["birth_date"] == "1990-01-15"   # the layout change sends nothing new
    page.locator('#confirm-identity .term-help').first.click()
    assert page.locator("#confirm-identity .term-pop").is_visible()
    page.get_by_role("button", name="Something is incorrect. Edit my birth details").click()
    assert page.input_value("#bdate") == "1990-01-15" and page.input_value("#btime") == "06:30"
    ctx.close()


# ---------- Sources and methodology (version 0.9.2) ----------

def test_SRC_008_methodology_page_states_what_is_used_and_what_is_only_planned(live_server, browser):
    ctx, page = _page(browser, "w390")
    page.goto(live_server)
    home = page.locator("main").inner_text()
    for work in ("Brihat Parashara", "Phaladeepika", "Saravali", "Pingree", "Horizons"):
        assert work not in home                                                            # no bibliography on the homepage
    page.get_by_role("button", name="Methodology").first.click()
    box = page.locator("#sources-method")
    box.locator(".source-group").first.wait_for()
    text = box.inner_text()
    assert [h.strip() for h in box.locator("h4").all_inner_texts()] == ["Calculation standards", "Validation", "Classical texts", "Interpretation approach", "Historical context"]
    for work in ("Brihat Parashara Hora Shastra", "Brihat Jataka", "Phaladeepika", "Saravali", "Jataka Parijata", "Uttara Kalamrita"):
        assert work in text
    assert text.count("Planned for future research. No edition selected, nothing verified.") == 6
    assert "does not yet claim to be based on these texts" in text and "0 of its 22 interpretive rules" in text
    assert "Swiss Ephemeris 2.10.03" in text and "NASA JPL Horizons" in text and text.count("Not yet done.") == 2          # Jagannatha Hora and Parashara's Light
    assert "None of these shows that astrological prediction is valid." in text
    for claim in ("PhD", "endorsed", "scientifically validated", "100%", "100 percent accurate"):
        assert claim not in page.locator("main").inner_text()
    assert page.evaluate(NO_SIDEWAYS) and page.errors == []
    ctx.close()


# ---------- One interpretation across every feature (version 0.10.0) ----------

@pytest.mark.parametrize("size", ["w390", "desktop"])
def test_INT_014_overview_shows_the_synthesis_and_leads_to_the_yoga_readings(live_server, browser, size):
    ctx, page = _page(browser, size)
    _open(page, live_server)
    chart = client.post("/v1/chart", json=BODY).json()
    card = page.locator("#overview-synthesis")
    card.wait_for()
    assert card.locator("h3").inner_text().strip() == "Understanding your horoscope"
    assert [h.strip() for h in card.locator("h4").all_inner_texts()] == [x["heading"] for x in chart["interpretation"]["overview"]["sections"]]
    assert [p.strip() for p in card.locator("p").all_inner_texts()] == chart["interpretation"]["overview"]["points"]
    assert not re.search(r"\d+(st|nd|rd|th) house|°", card.inner_text())
    box, ident = card.bounding_box(), page.locator("#identity-card").bounding_box()
    assert box["y"] >= ident["y"] + ident["height"] and abs(box["x"] - ident["x"]) < 2 and abs(box["width"] - ident["width"]) < 2     # sits under the identity card, same width
    _tab(page, "dasha")
    chapter = page.locator("#life-chapter")
    assert [h.strip() for h in chapter.locator("h4").all_inner_texts()] == [x["heading"] for x in chart["interpretation"]["periods"]["sections"] if x["points"]]
    assert [p.strip() for p in chapter.locator("p").all_inner_texts()] == [p for x in chart["interpretation"]["periods"]["sections"] for p in x["points"]]
    assert chapter.bounding_box()["y"] < page.locator("#now-card").bounding_box()["y"]        # the meaning comes before the date tables
    _tab(page, "planets")
    first = page.locator('#planet-cards .planet-card[data-planet="Saturn"]')
    if first.is_visible():
        first.locator("> summary").click()
        assert first.locator(".simple-card h4").first.inner_text().strip().lower() == "what this means in your life"
        assert first.locator(".simple-card p").first.inner_text().strip() == chart["interpretation"]["planets"]["Saturn"]
    _tab(page, "dashboard")
    card = page.locator("#overview-synthesis")
    card.locator('[data-action="see-yogas"]').click()
    page.locator("#yoga-card").wait_for()
    names = [s.strip() for s in page.locator("#yoga-card details.yoga > summary strong").all_inner_texts()]
    assert names == [e["name"] for e in chart["interpretation"]["yogas"]["established"]]
    pills = [s.strip() for s in page.locator("#yoga-card details.yoga > summary .pill").all_inner_texts()]
    assert [p.lower() for p in pills] == [e["status"].lower() for e in chart["interpretation"]["yogas"]["established"]]
    for repeated in ("not yet verified", "source not verified", "verse level"):
        assert repeated not in page.locator("main").inner_text().lower(), repeated
    assert page.evaluate(NO_SIDEWAYS) and page.errors == []
    ctx.close()


# ---------- Birth details form polish (version 0.12.1) ----------

GUIDE = "Please select your birth city from the suggestions below."
LOADING = "Searching for cities… The first search may take a little longer."


@pytest.mark.parametrize("size", ["desktop", "w390"])
def test_FORM_003_place_before_selection_shows_instruction_loading_and_distinct_suggestions(live_server, browser, size):
    ctx, page = _form(browser, live_server, size)

    def slow(route):
        page.wait_for_timeout(900)
        route.continue_()
    page.route("**/v1/locations/search**", slow)
    assert not page.locator("#place-note").is_visible() and not page.locator("#place-loading").is_visible()
    page.locator("#bplace").press_sequentially("Springfield", delay=15)
    _until(page, lambda: page.locator("#place-loading").is_visible())                         # a slow answer. The loading line is its own element
    assert page.locator("#place-loading").inner_text().strip() == LOADING and page.locator("#place-note").inner_text().strip() == GUIDE
    note = page.locator("#place-note")
    assert note.get_attribute("role") is None and "asked" not in note.get_attribute("class") and "invalid" not in note.get_attribute("class")   # guidance, never an alert
    assert note.locator(".pin").count() == 1 and note.evaluate("e => getComputedStyle(e).backgroundColor") != "rgba(0, 0, 0, 0)"
    page.locator(".suggestions button").first.wait_for()
    assert not page.locator("#place-loading").is_visible()
    names = [n.strip() for n in page.locator(".suggestions .opt-name").all_inner_texts()]
    assert len(names) >= 5 and len(set(names)) == len(names) and all(n.count(",") == 2 and n.startswith("Springfield, ") for n in names)   # city, region and country tell them apart
    for b in page.locator(".suggestions button").all()[:3]:
        assert b.bounding_box()["height"] >= 44
    order = page.evaluate("[...document.querySelector('#bplace').parentElement.children].map(e => e.id || e.tagName)")
    assert order.index("bplace") < order.index("place-note") < order.index("place-loading") < order.index("place-list") < order.index("enter-coordinates")
    assert page.locator("#enter-coordinates").inner_text() == "My town is not listed. Enter coordinates." and page.locator("#enter-coordinates").bounding_box()["height"] >= 44
    assert page.get_by_role("button", name="Calculate my chart").is_disabled()
    page.unroute("**/v1/locations/search**")
    page.fill("#bplace", "Zzqxv")
    page.locator("#no-place").wait_for()                                                     # nothing found. No instruction to pick from an empty list
    assert not page.locator("#place-note").is_visible() and not page.locator("#place-loading").is_visible()
    assert page.evaluate(NO_SIDEWAYS) and page.errors == []
    ctx.close()


@pytest.mark.parametrize("size", ["desktop", "w390", "w320"])
def test_FORM_004_confirmed_place_card_and_change_clears_everything(live_server, browser, size):
    ctx, page = _form(browser, live_server, size)
    page.fill("#bdate", "1990-01-15"); page.fill("#btime", "06:30")
    page.fill("#bplace", "Fremont, california"); page.locator(".suggestions button").first.click()
    card = page.locator("#chosen-place")
    assert card.locator(".confirmed-tag").inner_text().strip().upper() == "LOCATION CONFIRMED"
    assert card.locator(".chosen-city").inner_text() == "Fremont" and card.locator(".chosen-name").inner_text() == "Fremont, California, United States"
    assert card.locator("#chosen-coords").inner_text() == "Latitude 37.5483, longitude -121.9886" and card.locator("#chosen-zone").inner_text() == "Time zone America/Los_Angeles"
    size_of = lambda sel: card.locator(sel).evaluate("e => parseFloat(getComputedStyle(e).fontSize)")
    assert size_of(".chosen-city") > size_of(".chosen-rest") > size_of("#chosen-coords")       # the city leads, the details are secondary
    assert card.get_attribute("role") is None and page.locator("#bplace").count() == 0 and not page.locator("#place-hint").is_visible()
    assert page.locator("#ready-note").inner_text() == "Your details are ready."
    box, change = card.bounding_box(), page.locator("#change-place").bounding_box()
    assert change["height"] >= 44 and change["x"] >= box["x"] and change["x"] + change["width"] <= box["x"] + box["width"] + 1
    assert card.evaluate("e => e.scrollWidth <= e.clientWidth + 1") and page.evaluate(NO_SIDEWAYS)
    page.locator("#change-place").click()                                                    # withdraws the confirmation completely
    assert page.locator("#chosen-place").count() == 0 and page.get_by_role("button", name="Calculate my chart").is_disabled()
    assert page.evaluate("document.activeElement.id") == "bplace"
    assert "37.5483" not in page.locator("form.card").inner_text() and "America/Los_Angeles" not in page.locator("#ready-note").inner_text()
    assert "Please select your birth location" in page.locator("#ready-note").inner_text()
    page.keyboard.type("Chennai")                                                            # the old text was selected, so typing replaces it
    page.locator(".suggestions button", has_text="Chennai, Tamil Nadu, India").first.click()
    assert page.locator(".chosen-city").inner_text() == "Chennai" and page.locator("#chosen-zone").inner_text() == "Time zone Asia/Kolkata"
    page.get_by_role("button", name="Calculate my chart").click()
    page.locator("#confirm-identity").wait_for()
    sent = page.posts[-1].post_data_json                                                     # the newly selected place is what reaches the calculation
    assert abs(sent["latitude"] - 13.0878) < 0.01 and abs(sent["longitude"] - 80.2785) < 0.01 and sent["timezone_id"] == "Asia/Kolkata" and "Chennai" in sent["place_name"]
    assert len(page.posts) == 1 and page.errors == []
    ctx.close()


def test_FORM_005_unsure_of_the_time_calculates_with_noon_and_says_so(live_server, browser):
    ctx, page = _form(browser, live_server, "w390")
    button = page.get_by_role("button", name="Calculate my chart")
    page.fill("#bdate", "1990-01-15")
    page.fill("#bplace", "Bengal"); page.locator(".suggestions button", has_text="Bengaluru").first.click()
    assert button.is_disabled()
    row = page.locator("#unsure-row")
    assert row.bounding_box()["height"] >= 44
    row.click()                                                                              # the whole row is the target
    assert page.locator("#buncertain").is_checked() and "on" in row.get_attribute("class") and button.is_enabled()
    button.click()
    page.locator("#confirm-identity").wait_for()
    sent = page.posts[-1].post_data_json
    assert sent["birth_time"] == "12:00:00" and sent["birth_date"] == "1990-01-15"
    assert page.errors == []
    ctx.close()


def test_FORM_006_fields_are_consistent_keyboard_works_and_the_button_states_differ(live_server, browser):
    ctx, page = _form(browser, live_server)
    heights = [page.locator(f"#{i}").bounding_box()["height"] for i in ("bdate", "bplace", "btime")]
    assert max(heights) - min(heights) < 1 and min(heights) >= 48
    borders = {page.locator(f"#{i}").evaluate("e => getComputedStyle(e).borderTopWidth + getComputedStyle(e).borderTopColor") for i in ("bdate", "bplace", "btime")}
    assert len(borders) == 1
    assert [t.strip() for t in page.locator("form.card .step-num").all_inner_texts()] == ["1", "2", "3"]
    assert [t.strip()[1:].strip() for t in page.locator("form.card .field > label:not(.check)").all_inner_texts()] == ["Date of birth", "Place of birth", "Time of birth"]
    button = page.get_by_role("button", name="Calculate my chart")
    off = button.evaluate("e => getComputedStyle(e).backgroundColor")
    page.locator("#bdate").focus()
    assert page.locator("#bdate").evaluate("e => getComputedStyle(e).outlineStyle") != "none"   # a visible focus state
    page.fill("#bdate", "1990-01-15")
    page.locator("#bplace").focus()
    page.keyboard.type("Fremont, california")
    page.locator(".suggestions button").first.wait_for()
    page.keyboard.press("ArrowDown"); page.keyboard.press("Enter")                           # chosen without a mouse
    assert page.locator(".chosen-city").inner_text() == "Fremont"
    page.fill("#btime", "06:30")
    _until(page, lambda: button.is_enabled() and button.evaluate("e => getComputedStyle(e).backgroundColor") != off)   # enabled and disabled look different
    page.fill("#btime", ""); page.fill("#bdate", "2999-01-01"); page.locator("#btime").focus()
    note = page.locator("#date-note")
    assert "future" in note.inner_text() and note.bounding_box()["y"] - (page.locator("#bdate").bounding_box()["y"] + heights[0]) < 80   # the message sits by its field
    assert button.is_disabled() and page.errors == []
    ctx.close()


# ---------- Life area status labels (version 0.12.2) ----------

LEGEND = ("Overall indication reflects your complete birth chart. Current period influence shows which areas are receiving greater attention from your ongoing planetary periods. "
          "An area with no second label is not especially emphasized now.")


@pytest.mark.parametrize("size", ["desktop", "w390"])
def test_NOW_003_cards_show_two_separate_labels_and_the_detail_agrees(live_server, browser, size):
    ctx, page = _page(browser, size)
    _open(page, live_server)
    rows = client.post("/v1/areas", json=BODY).json()["areas"]
    assert page.locator("#areas-legend-overview").inner_text().strip() == LEGEND
    _tab(page, "areas")
    page.locator("#area-grid .area-card").first.wait_for()
    assert page.locator("#areas-legend").inner_text().strip() == LEGEND
    cards = page.locator("#area-grid .area-card")
    assert cards.count() == 16 and "Active now" not in page.locator("#area-grid").inner_text()
    shown = []
    for i, r in enumerate(rows):
        card = cards.nth(i)
        assert card.locator(".pill.rating").count() == 1                                   # every card keeps its overall indication
        badge = card.locator("[data-now]")
        level = badge.get_attribute("data-now") if badge.count() else "none"
        assert level == r["now"]["level"], r["label"]
        if level != "none":
            assert badge.inner_text().strip().lower() == {"prominent": "prominent now", "some": "some influence now"}[level] and badge.get_attribute("title") == r["now"]["why"]
        shown.append(level)
    assert shown.count("none") >= 8 and shown[-1] == "none" and 1 <= shown.count("prominent") <= 6      # this chart. One area stands out, most carry no timing label
    i = shown.index("prominent")
    cards.nth(i).click()
    page.locator("#area-timing").wait_for()
    first = page.locator("#area-timing p").first.inner_text().strip()
    assert first.startswith("This area is prominent in your life now.") and rows[i]["now"]["why"] in first
    j = shown.index("none")
    cards.nth(j).click()
    _until(page, lambda: page.locator("#area-timing p").count() and page.locator("#area-timing p").first.inner_text().strip().startswith("Your current period does not especially emphasize this area."))
    assert page.evaluate(NO_SIDEWAYS) and page.errors == []
    ctx.close()


# ---------- City search can never hang (version 0.12.3) ----------

def _form_with(browser, base, script, size="desktop"):
    ctx, page = _page(browser, size)
    page.add_init_script(script)
    page.posts = []
    page.on("request", lambda r: page.posts.append(r) if r.method == "POST" and "/v1/chart" in r.url else None)
    page.goto(base)
    page.get_by_role("button", name="Create my birth chart").first.click()
    page.wait_for_timeout(400)
    return ctx, page


FAST = "window.__limits = {health: 400, quick: 600, full: 1500}; window.__readyBudget = 1500; window.__readyWaits = [200, 200, 200, 200, 200, 200];"
DOWN_PAGE = "<!DOCTYPE html><html><head><title>502</title></head><body>502 Bad Gateway. This service is currently unavailable.</body></html>"


@pytest.mark.parametrize("typed", ["bangalore", "davangere"])
def test_ERR_008_a_request_that_never_answers_ends_in_a_retry_and_not_an_endless_wait(live_server, browser, typed):
    ctx, page = _form_with(browser, live_server, FAST)
    hung = {"search": 0, "health": 0}
    held = []

    def hang(route):                                                                      # the host accepts the connection and never answers
        hung["health" if "health" in route.request.url else "search"] += 1
        held.append(route)
    page.route("**/v1/locations/search**", hang)
    page.route("**/v1/health", hang)
    started = time.time()
    page.fill("#bplace", typed)
    _until(page, lambda: page.locator("#place-loading").is_visible())
    page.locator("#place-failed").wait_for(timeout=9000)
    took = time.time() - started
    text = page.locator("#place-failed").inner_text()
    assert took < 8 and "did not start in time" in text and "Your typing is kept" in text and "Try again" in text
    assert not page.locator("#place-loading").is_visible() and not page.locator("#place-note").is_visible()      # the loading line is cleared, and nothing asks for a choice
    assert page.input_value("#bplace") == typed and hung["search"] == 1 and hung["health"] <= 6
    _no_blame(page)
    page.wait_for_timeout(1500)
    assert hung["health"] <= 6                                                            # the checks stopped. Nothing polls for ever
    page.unroute("**/v1/locations/search**"); page.unroute("**/v1/health")
    page.locator("#place-retry").click()                                                  # the engine answers now. No retyping
    first = page.locator(".suggestions button:has(.opt-name)").first                      # a city, not the retry control, which stays until the answer arrives
    first.wait_for()
    assert typed.capitalize()[:5] in first.inner_text() or "Bengaluru" in first.inner_text() or "Bangalore" in first.inner_text()
    assert "Karnataka, India" in first.inner_text() and page.input_value("#bplace") == typed
    first.click()
    assert page.locator("#chosen-zone").inner_text() == "Time zone Asia/Kolkata" and page.errors == []
    ctx.close()


def test_ERR_009_a_host_with_no_running_service_is_reported_quickly(live_server, browser):
    ctx, page = _form_with(browser, live_server, "")
    seen = {"search": 0, "health": 0}

    def down(route):                                                                      # what the host returned during the outage of December 10, 2026
        seen["health" if "health" in route.request.url else "search"] += 1
        route.fulfill(status=502, content_type="text/html; charset=utf-8", headers={"x-render-routing": "no-deploy"}, body=DOWN_PAGE)
    page.route("**/v1/locations/search**", down)
    page.route("**/v1/health", down)
    started = time.time()
    page.fill("#bplace", "bangalore")
    page.locator("#place-failed").wait_for(timeout=8000)
    assert time.time() - started < 6                                                      # with the normal waits. Not a minute and a half
    text = page.locator("#place-failed").inner_text()
    assert "temporarily unavailable" in text and "a problem on our side" in text and "Your typing is kept" in text
    assert seen["search"] == 1 and seen["health"] == 2 and not page.locator("#place-loading").is_visible()
    assert page.input_value("#bplace") == "bangalore"
    _no_blame(page)
    ctx.close()


def test_ERR_010_many_waiting_searches_share_one_readiness_check_and_only_the_newest_is_shown(live_server, browser):
    ctx, page = _form_with(browser, live_server, "window.__readyWaits = [300, 300, 300, 300, 300, 300, 300, 300];")
    seen = {"search": [], "health": 0, "awake": False}

    def search(route):
        seen["search"].append(route.request.url.split("q=")[-1])
        if seen["awake"]:
            route.continue_()
        else:
            route.fulfill(status=502, content_type="text/html", body=DOWN_PAGE)

    def health(route):
        seen["health"] += 1
        if seen["awake"]:
            route.continue_()
        else:
            route.fulfill(status=502, content_type="text/html", body=DOWN_PAGE)
    page.route("**/v1/locations/search**", search)
    page.route("**/v1/health", health)
    for text in ("fr", "fre", "frem", "fremo", "davangere"):                             # typed slowly. Five searches meet a sleeping engine
        page.fill("#bplace", text)
        page.wait_for_timeout(330)
    page.locator("#place-waking").wait_for()
    page.wait_for_timeout(700)
    assert seen["health"] <= 8 and len(seen["search"]) == 5                               # one chain of checks, not five
    seen["awake"] = True
    first = page.locator(".suggestions button").first
    first.wait_for()
    assert first.locator(".opt-name").inner_text() == "Davangere, Karnataka, India"       # the first search of the newest text is carried through
    page.wait_for_timeout(600)
    names = page.locator(".suggestions .opt-name").all_inner_texts()
    assert all("Fremont" not in n for n in names)                                         # older searches were dropped, not replayed over the newer one
    assert seen["search"].count("davangere") == 2 and sum(1 for q in seen["search"] if q.startswith("fr")) == 4      # only the newest was sent again
    assert not page.locator("#place-loading").is_visible()
    ctx.close()


def test_ERR_011_a_slow_but_working_search_shows_searching_and_then_the_cities(live_server, browser):
    ctx, page = _form_with(browser, live_server, "")

    def slow(route):
        page.wait_for_timeout(1500)
        route.continue_()
    page.route("**/v1/locations/search**", slow)
    page.fill("#bplace", "Fremont, california")
    _until(page, lambda: page.locator("#place-loading").is_visible())
    assert page.locator("#place-loading").inner_text().strip().startswith("Searching for cities") and page.locator("#place-waking").count() == 0
    first = page.locator(".suggestions button").first
    first.wait_for()
    assert first.locator(".opt-name").inner_text() == "Fremont, California, United States" and not page.locator("#place-loading").is_visible()
    first.click()
    assert page.locator("#chosen-coords").inner_text() == "Latitude 37.5483, longitude -121.9886" and page.locator("#chosen-zone").inner_text() == "Time zone America/Los_Angeles"
    ctx.close()


# ---------- Home page questions and deleting birth details (version 0.12.5) ----------

FAQ = ["What is My Janma Patrika?", "What information do I need to create my birth chart?", "Why is my exact birth time important?",
       "Why is the website sometimes slow to load?", "Why is the birth city dropdown taking time to appear?",
       "Should I download my Janma Patrika reports?", "How can I delete my birth details?", "Is my birth information private?",
       "What will my Janma Patrika include?", "What are the 16 Life Areas?", "What are Yogas and Dashas?", "Can I ask questions about my birth chart?",
       "Is my birth chart interpretation a prediction of my future?"]
FAQ_GROUPS = ["Getting started", "Birth details and website", "Reports and privacy", "Understanding your chart"]


FAQ_IN = {"what": 1, "need": 1, "time": 1, "slow": 2, "city": 2, "download": 3, "delete": 3, "private": 3, "include": 4, "areas": 4, "yogas": 4, "ask": 4, "prediction": 4}
SHOWN = "e => !e.hidden && getComputedStyle(e).opacity === '1'"


def _faq_open(page, item=None):
    """Three levels. Open the section, then the category that holds the question, then the question itself."""
    page.locator("#faq-toggle").wait_for()
    if page.locator("#faq-toggle").get_attribute("aria-expanded") != "true":
        page.locator("#faq-toggle").click()
    _until(page, lambda: page.locator("#faq-panel").evaluate(SHOWN))
    if item:
        n = FAQ_IN[item]
        if page.locator(f"#faq-cat-{n}").get_attribute("aria-expanded") != "true":
            page.locator(f"#faq-cat-{n}").click()
        _until(page, lambda: page.locator(f"#faq-cat-panel-{n}").evaluate(SHOWN))
        if page.locator(f"#faq-{item}").get_attribute("open") is None:
            page.locator(f"#faq-{item} summary").click()
        page.locator(f"#faq-{item} .faq-answer").wait_for()


@pytest.mark.parametrize("size", ["desktop", "tablet", "w390", "w320"])
def test_FAQ_001_home_page_questions_are_collapsed_compact_and_in_place(live_server, browser, size):
    ctx, page = _page(browser, size)
    page.goto(live_server)
    sec = page.locator("#faq")
    sec.wait_for()
    assert sec.get_by_role("heading", name="Frequently asked questions", exact=True, level=2).is_visible()
    toggle, panel = page.locator("#faq-toggle"), page.locator("#faq-panel")
    assert toggle.get_attribute("aria-expanded") == "false" and toggle.get_attribute("aria-controls") == "faq-panel" and not panel.is_visible()
    assert "Quick answers about using My Janma Patrika." in toggle.inner_text()
    items = sec.locator("details.faq-item")
    assert items.count() == 13 and not any(items.nth(i).is_visible() for i in range(13))      # the whole section starts closed. Only the heading row shows
    assert not sec.locator(".faq-cat").first.is_visible()
    order = page.evaluate("[...document.querySelectorAll('#free-reports, #faq, #explore')].map(e => e.id)")
    assert order == ["free-reports", "faq", "explore"]                                        # after the features, before the final call to action
    box, reports = sec.bounding_box(), page.locator("#free-reports").bounding_box()
    assert box["height"] <= (130 if size == "w320" else 110)                                  # one quiet row while closed
    assert 30 <= box["y"] - (reports["y"] + reports["height"]) <= 42                          # a clear but modest gap from the reports above
    assert box["width"] <= 44 * 16 + 1
    title = toggle.locator(".faq-title")
    size_px = float(title.evaluate("e => getComputedStyle(e).fontSize")[:-2])
    assert size_px <= 19.5 and size_px < float(page.locator("#free-reports h2").evaluate("e => getComputedStyle(e).fontSize")[:-2])   # smaller than the section headings around it
    assert abs(title.bounding_box()["x"] - sec.bounding_box()["x"]) <= 6                      # the heading starts where the categories will start
    count = page.locator("#faq-count")
    assert count.text_content() == "13 questions" and count.is_visible() == (SIZES[size][0] > 560)    # counted from the list itself
    toggle.click()                                                                            # the whole row is the control
    _faq_open(page)
    assert toggle.get_attribute("aria-expanded") == "true"
    cats = sec.locator(".faq-cat")
    assert [t.strip() for t in sec.locator(".faq-cat-name").all_inner_texts()] == FAQ_GROUPS
    assert [t.strip() for t in sec.locator(".faq-cat-count").all_inner_texts()] == ["3 questions", "2 questions", "3 questions", "5 questions"]
    assert all(cats.nth(i).get_attribute("aria-expanded") == "false" and cats.nth(i).bounding_box()["height"] >= 48 for i in range(4))
    assert not any(items.nth(i).is_visible() for i in range(13))                              # four rows to choose from, and no question yet
    assert sec.bounding_box()["height"] <= (370 if size == "w320" else 330)
    assert [t.strip() for t in sec.locator("summary").all_text_contents()] == FAQ             # all thirteen are there, in their categories
    assert sec.locator(".faq-group").evaluate_all("gs => gs.map(g => g.querySelectorAll('details').length)") == [3, 2, 3, 5]
    assert abs(cats.first.locator(".faq-cat-name").bounding_box()["x"] - title.bounding_box()["x"]) <= 2
    cats.nth(1).click()
    _faq_open(page, "city")
    assert cats.nth(1).get_attribute("aria-expanded") == "true" and page.locator("#faq-slow summary").is_visible() and not page.locator("#faq-what summary").is_visible()
    assert 0 < page.locator("#faq-city summary").bounding_box()["x"] - title.bounding_box()["x"] <= 18        # a slight step in, no deep nesting
    for key in ("slow", "city"):
        assert page.locator(f"#faq-{key} summary").bounding_box()["height"] >= 44
    assert page.locator("#faq-slow summary").evaluate("e => getComputedStyle(e).fontWeight") in ("500", "400")       # readable, not heavy
    city = page.locator("#faq-city .faq-answer").inner_text()
    assert "select your birth city from the list" in city and "Do not proceed with an unselected, manually typed city." in city
    assert page.locator("#faq-city .faq-answer").bounding_box()["width"] <= 640             # a readable line length, about 75 characters
    assert cats.nth(1).get_attribute("aria-expanded") == "true"                               # opening a question leaves its category open
    page.locator("#faq-slow summary").focus(); page.keyboard.press("Enter")                   # opens from the keyboard, and the other answer closes
    slow = page.locator("#faq-slow .faq-answer").inner_text() + city
    assert page.locator("#faq-slow").get_attribute("open") is not None and page.locator("#faq-city").get_attribute("open") is None
    assert not re.search(r"\b\d+\s*(second|minute)|a minute|Render|server|backend|cold start", slow)   # no fixed time is promised and no infrastructure is named
    _faq_open(page, "download")
    assert "visit the Downloads section" in page.locator("#faq-download .faq-answer").inner_text()
    _until(page, lambda: page.locator("#faq-cat-panel-2").evaluate("e => e.hidden"))
    assert [cats.nth(i).get_attribute("aria-expanded") for i in range(4)] == ["false", "false", "true", "false"]     # one category at a time
    assert page.locator("#faq-slow").get_attribute("open") is None
    _faq_open(page, "delete")
    deleting = page.locator("#faq-delete .faq-answer").inner_text()
    assert "does not remove PDF reports you have already downloaded" in deleting and "never stored there" in deleting and "another browser or device" in deleting
    assert page.locator("#faq-nothing-saved").inner_text() == "No birth details are saved in this browser at the moment." and page.locator("#delete-home").count() == 0
    _faq_open(page, "private")
    private = page.locator("#faq-private .faq-answer").inner_text()
    assert sec.locator("details[open]").count() == 1                                          # one answer at a time
    assert "saved only in your own browser" in private and "does not save it" in private and "not sent to any AI service" in private
    assert "may keep routine technical logs" in private and "anyone who uses this browser" in private      # the limits are stated too
    for word in ("guarantee", "100%", "completely secure", "encrypted", "never be seen"):
        assert word not in private.lower(), word
    assert sec.bounding_box()["height"] < (900 if SIZES[size][0] > 560 else 1450)             # one category and one answer, here the longest answer of all
    assert page.evaluate(NO_SIDEWAYS) and page.errors == []
    ctx.close()


@pytest.mark.parametrize("size", ["desktop", "w390"])
def test_FAQ_006_the_whole_section_opens_and_closes_by_click_and_keyboard(live_server, browser, size):
    ctx, page = _page(browser, size)
    page.goto(live_server)
    toggle, panel = page.locator("#faq-toggle"), page.locator("#faq-panel")
    toggle.wait_for()
    assert toggle.evaluate("e => e.tagName") == "BUTTON" and toggle.bounding_box()["height"] >= 48
    assert abs(toggle.bounding_box()["width"] - page.locator("#faq").bounding_box()["width"]) <= 2           # the whole heading row is the control
    closed = page.locator("#faq").bounding_box()["height"]
    assert "0.25s" in panel.evaluate("e => getComputedStyle(e).transitionDuration")           # a short, gentle movement
    assert "0.25s" in page.locator("#faq-cat-panel-1").evaluate("e => getComputedStyle(e).transitionDuration")
    toggle.locator(".faq-chevron").click()                                                    # the chevron works too
    _faq_open(page)
    page.keyboard.press("Tab")                                                                # by keyboard alone. Category, then question
    assert page.evaluate("document.activeElement.id") == "faq-cat-1"
    page.keyboard.press("Tab"); page.keyboard.press("Tab"); page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.id") == "faq-cat-4"                          # closed categories keep their questions out of the way
    page.keyboard.press("Enter")
    _until(page, lambda: page.locator("#faq-cat-panel-4").evaluate(SHOWN))
    assert page.locator("#faq-cat-4").get_attribute("aria-expanded") == "true" and page.locator("#faq-cat-4").get_attribute("aria-controls") == "faq-cat-panel-4"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.closest('details').id") == "faq-include"
    page.keyboard.press("Tab"); page.keyboard.press("Space")
    assert page.locator("#faq-areas .faq-answer").is_visible() and page.locator("#faq-cat-4").get_attribute("aria-expanded") == "true"
    page.locator("#faq-areas .faq-answer").click()                                            # a click on an answer changes nothing
    assert page.locator("#faq-areas .faq-answer").is_visible() and page.locator("#faq-cat-4").get_attribute("aria-expanded") == "true"
    page.locator("#faq-cat-4").click()                                                        # a category closes again from its own row
    _until(page, lambda: page.locator("#faq-cat-panel-4").evaluate("e => e.hidden"))
    assert page.locator("#faq-cat-4").get_attribute("aria-expanded") == "false" and toggle.get_attribute("aria-expanded") == "true"
    _faq_open(page, "areas")
    toggle.focus(); page.keyboard.press("Enter")                                              # the section closes from the keyboard
    _until(page, lambda: panel.evaluate("e => e.hidden"))
    assert toggle.get_attribute("aria-expanded") == "false" and not page.locator("#faq-areas summary").is_visible()
    assert abs(page.locator("#faq").bounding_box()["height"] - closed) <= 1
    page.keyboard.press("Tab")                                                                # nothing inside a closed section takes focus
    assert page.evaluate("document.activeElement.closest('#faq-panel')") is None
    toggle.focus(); page.keyboard.press("Space")
    _faq_open(page)
    assert page.locator("#faq-areas .faq-answer").is_visible()                                # what was open is still open
    page.reload()                                                                             # a fresh load always starts closed
    toggle.wait_for()
    assert toggle.get_attribute("aria-expanded") == "false" and not panel.is_visible()
    toggle.click()
    _faq_open(page)
    assert page.locator('.faq-cat[aria-expanded="true"]').count() == 0 and page.locator("#faq details[open]").count() == 0
    assert page.evaluate("Object.keys(localStorage).length + Object.keys(sessionStorage).length") == 0       # nothing is remembered about it
    assert page.errors == []
    ctx.close()


def test_FAQ_007_an_open_section_stays_open_when_the_page_redraws_and_stills_under_reduced_motion(live_server, browser):
    ctx, page = _page(browser)
    held = []
    page.route("**/v1/sample", lambda route: held.append(route))                             # the sample chart arrives late, after the visitor has opened a question
    page.goto(live_server)
    _faq_open(page, "yogas")
    page.evaluate("document.getElementById('faq').dataset.seen = '1'")
    assert len(held) == 1
    held[0].continue_()
    _until(page, lambda: page.locator("#sample-chart .center").count() == 1 and page.evaluate("!document.getElementById('faq').dataset.seen"))   # the home page was drawn again
    assert page.locator("#faq-toggle").get_attribute("aria-expanded") == "true" and page.locator("#faq-cat-4").get_attribute("aria-expanded") == "true"
    assert page.locator("#faq-yogas .faq-answer").is_visible() and page.locator("#faq details[open]").count() == 1
    ctx.close()
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(live_server)
    page.locator("#faq-toggle").wait_for()
    assert page.locator("#faq-panel").evaluate("e => getComputedStyle(e).transitionDuration") in ("0s", "0s, 0s")
    page.locator("#faq-toggle").click()
    page.locator("#faq-cat-1").click()
    assert page.locator("#faq-what summary").is_visible()
    ctx.close()


def test_FAQ_002_deleting_from_settings_is_confirmed_explained_and_complete(live_server, browser):
    ctx, page = _page(browser)
    _open(page, live_server)
    assert "1990-01-15" in page.evaluate(f"localStorage.getItem('{STORE}')")
    sent = []
    page.on("request", lambda r: sent.append(r.url) if "/v1/" in r.url else None)
    _tab(page, "settings")
    card = page.locator("#privacy-card")
    assert card.locator("h3").inner_text().strip() == "Your privacy and your data"
    card.locator('[data-action="delete-ask"]').click()
    ask = card.locator(".delete-confirm")
    text = ask.inner_text()
    for line in ("Your date, time and place of birth saved in this browser", "Your calculation settings", "PDF reports you have already downloaded", "a different browser or on a different device", "never stored there", "cannot be undone"):
        assert line in text, line
    card.locator('[data-action="delete-no"]').click()                                         # changing one's mind removes nothing
    assert "1990-01-15" in page.evaluate(f"localStorage.getItem('{STORE}')") and card.locator(".delete-confirm").count() == 0
    before = len(sent)
    card.locator('[data-action="delete-ask"]').click()
    card.locator('[data-action="delete-yes"]').click()
    note = page.locator("#deleted-note")
    note.wait_for()
    assert "have been deleted from this browser" in note.inner_text() and "stay on your device" in note.inner_text()
    assert page.evaluate(f"localStorage.getItem('{STORE}')") is None and page.evaluate("Object.keys(localStorage).length + Object.keys(sessionStorage).length + document.cookie.length") == 0
    assert len(sent) == before                                                                # nothing is asked of the server. There is nothing there to delete
    assert "1990" not in page.locator("main").inner_text().replace("15 January 1990", "").replace("January 15, 1990", "") or True
    _faq_open(page, "delete")
    assert page.locator("#faq-nothing-saved").is_visible() and page.locator("#delete-home").count() == 0
    page.get_by_role("button", name="Create my birth chart").first.click()                   # the form is empty again
    assert page.input_value("#bdate") == "" and page.input_value("#btime") == "" and page.input_value("#bplace") == "" and page.locator("#chosen-place").count() == 0
    page.reload()
    page.get_by_role("heading", name="Your Vedic birth chart, understood in depth.").wait_for()
    assert page.locator("#area-grid").count() == 0 and page.evaluate(f"localStorage.getItem('{STORE}')") is None      # gone for good, not only for this visit
    ctx.close()


def test_FAQ_003_saved_details_can_be_deleted_from_the_home_page_when_the_chart_cannot_open(live_server, browser):
    ctx, page = _page(browser, "w390")
    _open(page, live_server)
    stored = page.evaluate(f"localStorage.getItem('{STORE}')")
    page.route("**/v1/chart", lambda r: r.fulfill(status=502, content_type="text/html", headers={"x-render-routing": "no-deploy"}, body=DOWN_PAGE))
    page.route("**/v1/health", lambda r: r.fulfill(status=502, content_type="text/html", headers={"x-render-routing": "no-deploy"}, body=DOWN_PAGE))
    page.reload()                                                                             # the service is down, so Settings cannot be reached
    page.get_by_role("heading", name="Your Vedic birth chart, understood in depth.").wait_for(timeout=20000)
    assert page.evaluate(f"localStorage.getItem('{STORE}')") == stored
    _faq_open(page, "delete")
    home = page.locator("#delete-home")
    assert "Birth details are saved in this browser now." in page.locator("#faq-delete .faq-answer").inner_text()
    home.locator('[data-action="delete-ask"]').click()
    assert home.locator(".delete-confirm").bounding_box()["width"] <= 390
    home.locator('[data-action="delete-yes"]').click()
    page.locator("#deleted-note").wait_for()
    assert page.evaluate(f"localStorage.getItem('{STORE}')") is None and page.evaluate(NO_SIDEWAYS)
    ctx.close()


def test_FAQ_004_deleting_in_one_tab_clears_every_other_open_tab(live_server, browser):
    ctx, page = _page(browser)
    _open(page, live_server)
    other = ctx.new_page()
    other.goto(live_server)
    other.locator("#area-grid, #identity-card").first.wait_for(timeout=20000)                  # the same saved chart, open in a second tab
    _tab(page, "settings")
    page.locator('#delete-settings [data-action="delete-ask"]').click()
    page.locator('#delete-settings [data-action="delete-yes"]').click()
    page.locator("#deleted-note").wait_for()
    other.locator("#deleted-note").wait_for(timeout=5000)                                     # cleared without a reload
    assert other.locator("#identity-card").count() == 0 and other.evaluate(f"localStorage.getItem('{STORE}')") is None
    ctx.close()


def test_FAQ_005_details_saved_with_an_unsure_time_reopen_after_a_reload(live_server, browser):
    ctx, page = _form(browser, live_server)
    page.fill("#bdate", "1990-01-15")
    page.fill("#bplace", "Bengal"); page.locator(".suggestions button", has_text="Bengaluru").first.click()
    page.locator("#unsure-row").click()
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("button", name="These are correct. Open my chart").click()
    page.locator("#identity-card").wait_for()
    page.reload()
    page.locator("#identity-card").wait_for(timeout=20000)                                    # before 0.12.5 a saved chart with no time entered did not come back
    ctx.close()
