"""Regression audit in a real browser. Each test carries the ID used in docs/END_TO_END_TEST_REPORT.md.

Skipped when Playwright or a browser is not installed. The birth used is invented.
"""
import json

import pytest
from fastapi.testclient import TestClient

from jyotisha.api import app

client = TestClient(app)
SIZES = {"desktop": (1366, 850), "tablet": (820, 1100), "mobile": (390, 800)}
TABS = ["Dashboard", "My Kundli", "Planetary Positions", "Dasha", "Ask My Astrologer", "Learn Jyotisha", "Settings"]
STORE = "jyotisha.profile.v1"


def _page(browser, size="desktop"):
    w, h = SIZES[size]
    ctx = browser.new_context(viewport={"width": w, "height": h})
    page = ctx.new_page()
    page.console_errors, page.failed = [], []
    page.on("console", lambda m: page.console_errors.append(m.text) if m.type == "error" else None)
    page.on("requestfailed", lambda r: page.failed.append(r.url))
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


def _to_dashboard(page, base, **kw):
    page.goto(base)
    _fill(page, **kw)
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Does this look like you?").wait_for()
    page.get_by_role("button", name="Confirm and generate my Kundli").click()
    page.locator("#explore-card").wait_for()


def _tab(page, name):
    page.locator("#main-nav").get_by_role("button", name=name, exact=True).click()
    page.wait_for_timeout(250)


def test_E2E_001_landing_page_explains_the_product_and_shows_a_real_sample_chart(live_server, browser):
    ctx, page = _page(browser)
    page.goto(live_server)
    assert page.get_by_role("heading", name="Your birth chart, explained in plain English").is_visible()
    assert page.get_by_role("button", name="Create my birth chart").count() == 2
    assert page.locator(".steps .step").count() == 3
    page.locator("#sample-chart .kundli").wait_for()
    sample = client.get("/v1/sample").json()
    assert page.locator("#sample-chart .kundli .sign").count() == 12
    assert page.locator("#sample-chart .body-chip").count() == 10
    for name, sign in sample["vargas"]["1"]["placements"].items():
        box = page.locator(f'#sample-chart .sign[data-rashi="{sign}"]')
        assert box.locator(f'[data-point="{name}"]').count() == 1, name
    assert "An invented birth" in page.locator("#sample").inner_text()
    assert page.get_by_role("heading", name="How this chart is calculated").is_visible()
    assert "not scientifically established" in page.locator("#explore").inner_text()
    assert page.console_errors == [] and page.failed == []
    ctx.close()


def test_E2E_002_footer_credits_the_developer_and_has_no_source_code_link(live_server, browser):
    ctx, page = _page(browser)
    page.goto(live_server)
    footer = page.locator("footer")
    assert "Developed by Supriya Rajeev" in footer.inner_text()
    assert "Source code" not in footer.inner_text()
    assert footer.locator("a").count() == 0
    assert page.locator('a[href*="github.com"]').count() == 0
    ctx.close()


def test_E2E_003_form_names_the_missing_detail_and_calculates_nothing(live_server, browser):
    ctx, page = _page(browser)
    calls = []
    page.on("request", lambda r: calls.append(r.url) if "/v1/chart" in r.url else None)
    page.goto(live_server)
    page.get_by_role("button", name="Create my birth chart").first.click()
    submit = page.get_by_role("button", name="Calculate my chart")
    submit.click()
    assert "choose the date of birth" in page.locator(".notice.error").inner_text()
    page.fill("#bdate", "1990-01-15")
    submit.click()
    assert "choose the place of birth" in page.locator(".notice.error").inner_text()
    page.fill("#bplace", "Bengal")
    page.locator(".suggestions button", has_text="Bengaluru").first.click()
    submit.click()
    assert "enter the time of birth" in page.locator(".notice.error").inner_text()
    assert calls == [] and page.get_by_role("heading", name="Your birth details").is_visible()
    ctx.close()


def test_E2E_004_future_and_too_old_dates_are_stopped_in_the_form(live_server, browser):
    ctx, page = _page(browser)
    calls = []
    page.on("request", lambda r: calls.append(r.url) if "/v1/chart" in r.url else None)
    page.goto(live_server)
    _fill(page, date="2099-01-01")
    page.get_by_role("button", name="Calculate my chart").click()
    assert "in the future" in page.locator(".notice.error").inner_text()
    page.fill("#bdate", "1100-06-01")
    page.get_by_role("button", name="Calculate my chart").click()
    assert "1201 onward" in page.locator(".notice.error").inner_text()
    assert calls == []
    ctx.close()


def test_E2E_005_unknown_place_says_so_and_coordinates_can_be_entered_instead(live_server, browser):
    ctx, page = _page(browser)
    page.goto(live_server)
    page.get_by_role("button", name="Create my birth chart").first.click()
    page.fill("#bplace", "zzzzqqq")
    page.locator(".suggestions", has_text="No city found").wait_for()
    page.get_by_role("button", name="My town is not listed. Enter coordinates.").click()
    page.get_by_label("Place name").fill("My village")
    page.get_by_label("Latitude").fill("95")
    page.get_by_label("Longitude").fill("80.2707")
    page.get_by_role("button", name="Use these coordinates").click()
    assert "latitude between -90 and 90" in page.locator(".notice.error").inner_text()
    page.get_by_label("Latitude").fill("13.0827")
    page.get_by_role("button", name="Use these coordinates").click()
    assert "My village" in page.locator(".chosen-place").inner_text()
    page.fill("#bdate", "1990-01-01")
    page.fill("#btime", "12:00")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Does this look like you?").wait_for()
    assert "Asia/Kolkata" in page.locator("main").inner_text()
    ctx.close()


def test_E2E_006_ambiguous_city_lists_choices_with_region_and_time_zone(live_server, browser):
    ctx, page = _page(browser)
    page.goto(live_server)
    page.get_by_role("button", name="Create my birth chart").first.click()
    page.fill("#bplace", "Springfield")
    page.locator(".suggestions button").first.wait_for()
    labels = page.locator(".suggestions button").all_inner_texts()
    assert len(labels) >= 5 and len(set(labels)) == len(labels)
    assert all("America/" in t for t in labels)
    ctx.close()


def test_E2E_007_rejecting_the_identity_returns_to_the_form_and_an_edit_recalculates(live_server, browser):
    ctx, page = _page(browser)
    page.goto(live_server)
    _fill(page)
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Does this look like you?").wait_for()
    first = page.locator(".identity .tile").last.inner_text()
    assert "Dhanu" in first
    page.get_by_role("button", name="Something is incorrect. Review my birth details").click()
    assert page.input_value("#bdate") == "1990-01-15" and page.input_value("#btime") == "06:30"
    assert "Bengaluru" in page.locator(".chosen-place").inner_text()
    assert page.evaluate(f"window.localStorage.getItem('{STORE}')") is None            # nothing saved before confirming
    page.fill("#btime", "12:30")
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Does this look like you?").wait_for()
    second = page.locator(".identity .tile").last.inner_text()
    expected = client.post("/v1/birth-identity", json=dict(birth_date="1990-01-15", birth_time="12:30:00", latitude=12.97194,
                                                         longitude=77.59369, timezone_id="Asia/Kolkata")).json()["birth_identity"]["lagna"]
    assert expected in second and second != first
    ctx.close()


def test_E2E_008_settings_change_the_chart_and_survive_a_reload(live_server, browser):
    ctx, page = _page(browser)
    _to_dashboard(page, live_server)
    _tab(page, "Settings")
    page.select_option("#set-ayan", "raman")
    page.locator("dl.kv dd", has_text="B. V. Raman,").first.wait_for()
    page.select_option("#set-node", "true")
    page.locator("dl.kv dd", has_text="True node").first.wait_for()
    saved = json.loads(page.evaluate(f"window.localStorage.getItem('{STORE}')"))
    assert saved["config"] == {"ayanamsha": "raman", "node_type": "true"}
    page.reload()
    page.locator("#explore-card").wait_for()
    _tab(page, "Settings")
    assert page.input_value("#set-ayan") == "raman" and page.input_value("#set-node") == "true"
    body = dict(birth_date="1990-01-15", birth_time="06:30:00", latitude=12.97194, longitude=77.59369, timezone_id="Asia/Kolkata",
                config={"ayanamsha": "raman", "node_type": "true"})
    api = client.post("/v1/birth-identity", json=body).json()
    _tab(page, "Planetary Positions")
    row = page.locator("table.planets tbody tr", has=page.locator("td.name", has_text="Rahu")).first
    assert api["grahas"]["Rahu"]["degrees_in_rashi_dms"] in row.inner_text()
    ctx.close()


@pytest.mark.parametrize("size", ["desktop", "tablet", "mobile"])
def test_E2E_009_no_screen_scrolls_sideways_and_chart_text_is_never_clipped(live_server, browser, size):
    ctx, page = _page(browser, size)
    _to_dashboard(page, live_server)
    for name in TABS:
        _tab(page, name)
        wide = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert wide <= 1, (size, name, wide)
        for clipped in page.evaluate("[...document.querySelectorAll('.kundli .center')].map(c => c.scrollHeight - c.clientHeight)"):
            assert clipped <= 1, (size, name, clipped)
    _tab(page, "My Kundli")
    chips = page.evaluate("[...document.querySelectorAll('.kundli .body-chip')].map(c => parseFloat(getComputedStyle(c).fontSize))")
    assert len(chips) == 10 and min(chips) >= 10.0, (size, chips)                # planet labels stay readable
    assert page.console_errors == [] and page.failed == []
    ctx.close()


def test_E2E_010_kundli_shows_each_point_once_in_the_sign_the_table_gives(live_server, browser):
    ctx, page = _page(browser)
    _to_dashboard(page, live_server)
    _tab(page, "My Kundli")
    names = page.evaluate("[...document.querySelectorAll('.kundli-wrap .kundli .body-chip')].map(c => c.dataset.point)")
    assert sorted(names) == sorted(["Lagna", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"])
    table = {r.locator("td.name").inner_text(): r.locator('td[data-label="Sign"]').inner_text()
             for r in page.locator("table.planets tbody tr").all()}
    for point in names:
        sign_name = page.locator(f'.kundli-wrap .sign:has([data-point="{point}"]) .sname').inner_text()
        assert sign_name.lower() == table[point].lower(), point
    ctx.close()


def test_E2E_011_dashboard_separates_calculation_from_interpretation_and_shortcuts_answer(live_server, browser):
    ctx, page = _page(browser)
    _to_dashboard(page, live_server)
    labels = [t.lower() for t in page.locator(".kind-label").all_inner_texts()]
    assert labels == ["calculated from your birth details", "traditional interpretation"]
    assert page.locator("#running-card").is_visible() and page.locator(".identity .tile").count() == 5
    page.locator("#explore-card").get_by_role("button", name="Career", exact=True).click()
    page.locator(".msg.bot .direct").first.wait_for()
    assert "career" in page.locator(".msg.bot").first.inner_text().lower()
    assert page.locator('#main-nav button[aria-current="page"]').inner_text() == "Ask My Astrologer"
    ctx.close()


def test_E2E_012_empty_question_is_ignored_and_follow_ups_give_a_different_answer(live_server, browser):
    ctx, page = _page(browser)
    _to_dashboard(page, live_server)
    _tab(page, "Ask My Astrologer")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.fill("#chat-input", "    ")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.wait_for_timeout(400)
    assert page.locator(".msg").count() == 0
    page.fill("#chat-input", "How is my career?")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".msg.bot .direct").first.wait_for()
    first = page.locator(".msg.bot .direct").first.inner_text()
    page.fill("#chat-input", "What argues against this?")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".msg.bot").nth(1).locator(".direct").wait_for()
    second = page.locator(".msg.bot").nth(1).locator(".direct").inner_text()
    assert second != first and "against career" in second.lower()
    page.fill("#chat-input", "asdf qwer zxcv")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".msg.bot").nth(2).wait_for()
    assert "do not have sufficient verified chart evidence" in page.locator(".msg.bot").nth(2).inner_text()
    ctx.close()


def test_E2E_013_a_dropped_connection_is_retried_without_the_user_doing_anything(live_server, browser):
    ctx, page = _page(browser)
    seen = {"n": 0}

    def flaky(route):
        seen["n"] += 1
        if seen["n"] == 1:
            route.abort()
        elif seen["n"] == 2:
            route.fulfill(status=503, body="")           # what a gateway sends while the service wakes
        else:
            route.continue_()
    page.route("**/v1/chart", flaky)
    page.goto(live_server)
    _fill(page)
    page.get_by_role("button", name="Calculate my chart").click()
    page.get_by_role("heading", name="Does this look like you?").wait_for(timeout=30000)
    assert seen["n"] == 3
    ctx.close()


def test_E2E_014_a_slow_engine_shows_a_waiting_notice_that_clears(live_server, browser):
    ctx, page = _page(browser)

    def slow(route):
        page.wait_for_timeout(5200)
        route.continue_()
    page.route("**/v1/chart", slow)
    page.goto(live_server)
    _fill(page)
    page.get_by_role("button", name="Calculate my chart").click()
    note = page.locator("#slow-note")
    note.wait_for(state="visible", timeout=8000)
    assert "Waking up the calculation engine" in note.inner_text()
    page.get_by_role("heading", name="Does this look like you?").wait_for(timeout=15000)
    assert not note.is_visible()
    ctx.close()


def test_E2E_015_a_returning_visitor_sees_a_loading_state_then_the_chart(live_server, browser):
    ctx, page = _page(browser)
    _to_dashboard(page, live_server)

    def delayed(route):
        page.wait_for_timeout(1200)
        route.continue_()
    page.route("**/v1/chart", delayed)
    page.reload()
    page.get_by_role("heading", name="Opening your saved chart").wait_for()
    page.locator("#explore-card").wait_for()
    assert "Simha" in page.locator(".identity").inner_text()
    ctx.close()


def test_E2E_016_a_saved_chart_that_cannot_open_explains_why_and_offers_a_retry(live_server, browser):
    ctx, page = _page(browser)
    _to_dashboard(page, live_server)
    state = {"fail": True}

    def maybe(route):
        if state["fail"]:
            route.fulfill(status=422, content_type="application/json",
                          body=json.dumps({"detail": {"error": "time_resolution", "message": "Test failure message."}}))
        else:
            route.continue_()
    page.route("**/v1/chart", maybe)
    page.reload()
    alert = page.locator(".notice.error")
    alert.wait_for()
    assert "could not be opened" in alert.inner_text() and "Test failure message." in alert.inner_text()
    assert page.get_by_role("heading", name="Your birth chart, explained in plain English").is_visible()
    state["fail"] = False
    alert.get_by_role("button", name="Try again").click()
    page.locator("#explore-card").wait_for()
    ctx.close()


def test_E2E_017_privacy_page_opens_and_deleting_details_clears_the_browser(live_server, browser):
    ctx, page = _page(browser)
    _to_dashboard(page, live_server)
    page.locator("#privacy-link").click()
    text = page.locator("main").inner_text()
    assert "Privacy and terms" in text and "keeps nothing" in text and "No advertising" in text
    page.get_by_role("button", name="Back").click()
    page.locator("#explore-card").wait_for()
    _tab(page, "Settings")
    assert page.get_by_role("heading", name="What is available in this beta").is_visible()       # moved here, not removed
    page.get_by_role("button", name="Delete my birth details").click()
    page.get_by_role("heading", name="Your birth chart, explained in plain English").wait_for()
    assert page.evaluate(f"window.localStorage.getItem('{STORE}')") is None
    assert page.evaluate("window.localStorage.length") == 0 and page.evaluate("document.cookie") == ""
    ctx.close()


def test_E2E_018_birth_details_leave_the_browser_only_to_this_site(live_server, browser):
    ctx, page = _page(browser)
    urls = []
    page.on("request", lambda r: urls.append(r.url))
    _to_dashboard(page, live_server)
    _tab(page, "Ask My Astrologer")
    page.fill("#chat-input", "Tell me about my health")
    page.get_by_role("button", name="Ask", exact=True).click()
    page.locator(".msg.bot .direct").first.wait_for()
    _tab(page, "Learn Jyotisha")
    page.wait_for_timeout(800)
    assert urls and all(u.startswith(live_server) for u in urls), [u for u in urls if not u.startswith(live_server)]
    assert all("1990" not in u and "12.97" not in u for u in urls)               # nothing personal in any address
    ctx.close()


def test_E2E_019_dasha_screen_marks_exactly_one_current_period_at_each_level(live_server, browser):
    ctx, page = _page(browser)
    _to_dashboard(page, live_server)
    api = client.post("/v1/chart", json=dict(birth_date="1990-01-15", birth_time="06:30:00", latitude=12.97194, longitude=77.59369,
                                            timezone_id="Asia/Kolkata")).json()["running"]
    card = page.locator("#running-card").inner_text()
    for level in ("mahadasha", "antardasha", "pratyantardasha"):
        assert api[level]["lord"] in card
    _tab(page, "Dasha")
    assert page.locator("details.dasha-md").count() == 9
    open_md = page.locator("details.dasha-md[open]")
    assert open_md.count() == 1 and open_md.get_attribute("data-lord") == api["mahadasha"]["lord"]
    assert open_md.locator("summary .pill.ready").first.inner_text() == "Now"
    ctx.close()
