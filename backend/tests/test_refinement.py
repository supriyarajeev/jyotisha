"""Refinement round. Positioning, design rules, chart evidence, new endpoints and the three PDF reports.

Each test carries the ID used in docs/END_TO_END_TEST_REPORT.md. The births are invented.
"""
import re
from fractions import Fraction
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from jyotisha.api import app
from jyotisha.vargas import VARGA_GUIDE, VARGAS, degrees_to_change, varga_sign
from jyotisha.zodiac import RASHIS

client = TestClient(app)
WEB = Path(__file__).resolve().parents[1] / "jyotisha" / "web"
BODY = {"birth_date": "1990-01-15", "birth_time": "06:30:00", "latitude": 12.9716, "longitude": 77.5946,
        "place_name": "Bengaluru, India", "timezone_id": "Asia/Kolkata"}
PALETTE = {"#19283d", "#f6f7f5", "#326b68", "#b29a69", "#dce3e5"}
ORDER = [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 30, 60]


@pytest.fixture(scope="module")
def chart():
    r = client.post("/v1/chart", json=BODY)
    assert r.status_code == 200
    return r.json()


def _pdf_text(content: bytes) -> list:
    from pypdf import PdfReader
    return [" ".join((pg.extract_text() or "").split()) for pg in PdfReader(BytesIO(content)).pages]


# ---------- reference chart ----------

def test_REF_001_reference_birth_identity(chart):
    b = chart["record"]["birth_identity"]
    assert b["lagna"] == "Dhanu" and b["lagna_degrees"].startswith("26°08'")
    assert b["janma_rashi"] == "Simha" and chart["record"]["grahas"]["Moon"]["degrees_in_rashi_dms"].startswith("18°01'")
    assert (b["janma_nakshatra"], b["nakshatra_pada"], b["nakshatra_lord"]) == ("Purva Phalguni", 2, "Venus")
    c = chart["record"]["config"]
    assert c["ayanamsha"] == "lahiri" and c["node_type"] == "mean" and c["tradition"] == "parashari"


# ---------- positioning and design ----------

def test_POS_001_no_regional_beta_or_assistant_labels_anywhere_a_visitor_can_see():
    pages = [client.get(p).text for p in ("/", "/static/app.js", "/static/styles.css")]
    pages.append(str(client.post("/v1/learn", json=BODY).json()))
    pages.append(str(client.post("/v1/ask", json={**BODY, "question": "Give me my full reading"}).json()))
    pages.append(" ".join(_pdf_text(client.post("/v1/report.pdf", json=BODY).content)))
    pages.append(" ".join(_pdf_text(client.post("/v1/report.pdf", params={"kind": "comprehensive"}, json=BODY).content)))
    for text in pages:
        # The chart layout may be named. The product as a whole is never described as South Indian.
        text = text.replace("known as the South Indian format", "")        # the one technical reference, on the Methodology page
        for banned in ("South Indian", "Ask My Astrologer", "Public Beta", "beta", "prototype", "experimental", "AI model", "AI powered", "chatbot"):
            assert not re.search(r"\b" + re.escape(banned) + r"\b", text, re.I), banned


def test_POS_002_tagline_chart_label_and_consult_name():
    js = (WEB / "app.js").read_text()
    assert "Your Vedic birth chart, understood in depth." in js
    assert '"Birth Chart"' in js and '"Ask Jyotisha"' in js and "Rāśi" in js


def test_DES_001_only_the_five_palette_colours_and_their_neutrals():
    css = (WEB / "styles.css").read_text().lower()
    root = css[css.index(":root"):css.index("}", css.index(":root"))]
    assert PALETTE <= set(re.findall(r"#[0-9a-f]{6}", root))
    for banned in ("gradient(", "backdrop-filter", "text-shadow"):
        assert banned not in css, banned
    # No warm colour anywhere. Red minus blue stays small except for the single antique gold and the error red.
    for hexc in set(re.findall(r"#[0-9a-f]{6}\b", css)):
        r, g, b = int(hexc[1:3], 16), int(hexc[3:5], 16), int(hexc[5:7], 16)
        warm = r - b > 40 and r > g
        assert not warm or hexc in ("#b29a69",) or (r > 140 and g < 90), hexc


def test_DES_002_no_emoji_in_the_page_files():
    for name in ("index.html", "app.js", "styles.css"):
        text = (WEB / name).read_text()
        assert not re.search("[\U0001F300-\U0001FAFF☀-➿]", text), name


def test_DES_003_developer_credit_is_exact_and_quiet():
    html, css = client.get("/").text, (WEB / "styles.css").read_text()
    assert html.count('<p class="credit">Developed by Supriya Rajeev</p>') == 1
    rule = re.search(r"\.credit\s*\{([^}]*)\}", css).group(1)
    assert "font-weight: 400" in rule or "font-weight:400" in rule
    assert "<strong>Developed" not in html and "<b>Developed" not in html


def test_DES_004_fonts_are_served_from_this_server():
    r = client.get("/static/fonts/source-serif-4-latin-ext-wght-normal.woff2")
    assert r.status_code == 200 and len(r.content) > 10000
    assert "fonts.googleapis" not in client.get("/").text and "fonts.gstatic" not in (WEB / "styles.css").read_text()


# ---------- chart data the page draws ----------

def test_CHT_001_every_chart_carries_house_numbers_counted_from_its_own_lagna(chart):
    assert sorted(int(k) for k in chart["vargas"]) == ORDER
    for v in chart["vargas"].values():
        lagna = v["placements"]["Lagna"]
        assert v["house_of_sign"][str(lagna)] == 1 and sorted(v["house_of_sign"].values()) == list(range(1, 13))
        assert v["house_of_sign"][str(lagna % 12 + 1)] == 2


def test_CHT_002_planet_profiles_hold_every_detail_the_panel_shows(chart):
    assert list(chart["profiles"]) == ["Lagna", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
    sat = chart["profiles"]["Saturn"]
    assert sat["sanskrit"] == "Śani" and sat["headline"] == "Saturn in Dhanu, 1st house"
    labels = [f[0] for f in sat["facts"]]
    for needed in ("Sanskrit name", "Longitude", "Rāśi", "House", "Nakshatra", "Motion", "Dignity", "Rules", "Aspects"):
        assert needed in labels, needed
    assert sat["vargas"]["columns"] == ["Chart", "Name", "Sign", "Time sensitive"] and len(sat["vargas"]["rows"]) == 13
    for row in sat["vargas"]["rows"]:                      # the panel never disagrees with the charts
        n = int(row[0].lstrip("D"))
        assert row[2].startswith(RASHIS[chart["vargas"][str(n)]["placements"]["Saturn"] - 1][0])
    assert sat["role"] and sat["areas"]
    assert chart["profiles"]["Jupiter"]["facts"][labels.index("Motion")][1].startswith("Retrograde")


def test_CHT_003_birth_time_sensitivity_comes_from_real_recalculation(chart):
    ts = chart["time_sensitivity"]
    assert ts["columns"][1:] == ["Lagna", "Navamsa Lagna", "Janma Rashi or Nakshatra", "Pada"]
    assert [r[0] for r in ts["rows"]] == ["5 minutes either way", "15 minutes either way", "30 minutes either way"]
    assert ts["rows"][0][1] == "Same" and ts["rows"][2][1] == "Changes"          # Lagna at 26°08' is 3.9° from the boundary
    assert ts["rows"][0][2] == "Changes" and all(r[3] == "Same" for r in ts["rows"])
    assert any("D60" in n for n in ts["notes"]) and ts["sensitive"] and ts["not_sensitive"]


# ---------- life areas, periods, consultation ----------

def test_AREA_001_sixteen_areas_with_the_ten_part_structure():
    areas = client.post("/v1/areas", json=BODY).json()["areas"]
    assert len(areas) == 16 and {"id", "key", "label", "definition", "rating", "houses", "lords", "supporting", "opposing", "active_now"} <= set(areas[0])
    allowed = ["Houses and their lords", "Planetary placements and conditions", "Supporting and qualifying influences", "Divisional chart evidence", "Dasha timing"]
    for a in areas[:-1]:
        r = client.post("/v1/area", json={**BODY, "area": a["key"]})
        assert r.status_code == 200, a["key"]
        j = r.json()
        heads = [b["heading"] for b in j["plain_answer"]]
        assert heads[0] == "What this area represents" and heads[1] == "What your chart says" and heads[-1] == "Overall assessment", a["key"]
        assert set(heads[1:-1]) <= {"What your chart says", "Your strengths here", "What may take effort", "In everyday life", "Timing"} and "In everyday life" in heads, a["key"]
        m = j["main"]
        assert m["represents"] and len(m["suggests"]) >= 2 and m["takeaway"] and m["takeaway"] not in m["suggests"]
        heads = [x["heading"] for x in j["reasoning"]]
        assert heads[0] == "How the chart is read here" and heads[1:] == [h for h in allowed if h in heads] and heads[1] == "Houses and their lords"
        pb = j["principles_behind"]
        assert pb["principles"][0]["id"] == "P_LORD_FIRST" and pb["sources"] == [] and "P_WEIGHING" in [p["id"] for p in pb["principles"]]
        assert all(x["points"] for x in j["reasoning"]) and j["tables"] == []                    # nothing empty, and no fact printed a second time as a table
        assert j["rating"] == a["rating"] and j["limitations"] and "not certain outcomes" in j["note"]
        first = j["reasoning"][0]["points"][0]                                               # the placement is one level down, never the lead
        assert re.search(r"\d+(st|nd|rd|th) house", first) and any(lord in first for lord in a["lords"]), a["key"]
        assert not re.search(r"\d+(st|nd|rd|th) house", " ".join(m["suggests"])), a["key"]
        plain = " ".join(m["suggests"]) + m["takeaway"] + m["represents"]
        for word in ("kendra", "trikona", "dusthana", "upachaya", "Tradition expects", "tradition would"):
            assert word not in plain, (a["key"], word)


def test_AREA_002_career_reading_cites_this_chart():
    j = client.post("/v1/area", json={**BODY, "area": "career"}).json()
    assert j["rating"] == "Supporting indications" and j["area_id"] == "career_profession_purpose"
    text = " ".join(j["main"]["suggests"])
    assert "commerce, writing, analysis, software and communication" in text and not re.search(r"\d+(st|nd|rd|th) house|Mercury|Saturn", text)      # the meaning, without the placements
    assert j["reasoning"][0]["heading"] == "How the chart is read here"
    assert "Mercury, the planet governing your 10th house of career and public standing, is placed in the 1st house" in " ".join(j["reasoning"][0]["points"])
    assert j["main"]["challenges"] == ["At work, progress tends to come in steps, with responsibility arriving before reward."]
    deep = " ".join(p for x in j["reasoning"] for p in x["points"])
    assert "Kanya" in deep and "Dasamsa" in deep and "weighed" in j["principles_behind"]["derivation"]


def test_AREA_003_unknown_area_and_period_are_refused():
    assert client.post("/v1/area", json={**BODY, "area": "lottery"}).status_code == 422
    assert client.post("/v1/period", json={**BODY, "mahadasha": "Pluto"}).status_code == 422
    assert client.post("/v1/period", json={**BODY, "mahadasha": "Saturn", "antardasha": "Earth"}).status_code == 422


def test_DAS_001_any_period_can_be_explained_with_exact_dates(chart):
    j = client.post("/v1/period", json={**BODY, "mahadasha": "Jupiter", "antardasha": "Saturn"}).json()
    assert j["title"] == "Jupiter Mahadasha, Saturn Antardasha" and j["status"] == "Ahead"
    assert [b["heading"] for b in j["blocks"]] == ["Jupiter, the Mahadasha lord", "Saturn, the Antardasha lord", "How the two lords relate"]
    md = next(m for m in chart["dasha"]["mahadashas"] if m["lord"] == "Jupiter")
    ad = next(a for a in md["antardashas"] if a["lord"] == "Saturn")
    assert j["start"] == ad["start"] and j["end"] == ad["end"] and j["limits"]
    past = client.post("/v1/period", json={**BODY, "mahadasha": "Sun"}).json()
    assert past["status"] == "Past" and past["title"] == "Sun Mahadasha"
    now = client.post("/v1/period", json={**BODY, "mahadasha": chart["running"]["mahadasha"]["lord"]}).json()
    assert now["status"] == "Current"


@pytest.mark.parametrize("question,topic,needle", [
    ("What is my current Mahadasha?", "dasha", "Mahadasha"),
    ("Why is Saturn important in my chart?", "planet:Saturn", "Saturn"),
    ("Does my Navamsa support my birth chart?", "navamsa", "Navamsa Lagna is Vrishchika"),
    ("Tell me about my 10th house", "house:10", "Your 10th house is Kanya, ruled by Mercury"),
    ("How does my 10th house affect my career?", "career", "career"),
    ("Why do some career factors disagree?", "career", "support"),
    ("Explain the rule behind my career reading", "career", "rests on"),
    ("Why is this planet important?", "clarify", "Name the planet"),
    ("Will I buy a house?", "home", ""),
])
def test_ASK_001_consultation_answers_the_named_question_types(question, topic, needle):
    j = client.post("/v1/ask", json={**BODY, "question": question}).json()
    assert j["topic"] == topic, (question, j["topic"])
    assert needle in j["direct_answer"] + " " + " ".join(p for b in j["plain_answer"] for p in b["points"])
    assert j["suggested_followups"] and j["generated_by"].startswith("Worked out by fixed rules")


def test_ASK_002_reasoning_can_be_opened_in_more_detail():
    short = client.post("/v1/ask", json={**BODY, "question": "Tell me about my career"}).json()
    full = client.post("/v1/ask", json={**BODY, "question": "Explain the rule behind my career reading"}).json()
    heads = [b["heading"] for b in full["plain_answer"]]
    assert "How this area is judged, step by step" in heads and "How this area is judged, step by step" not in [b["heading"] for b in short["plain_answer"]]
    assert "Explain the rule behind this" in short["suggested_followups"]
    both = client.post("/v1/ask", json={**BODY, "question": "Why do some career factors disagree?"}).json()
    assert both["plain_answer"][0]["heading"] == "Why the chart points both ways"


def test_ASK_003_no_invented_verses_or_citations():
    for q in ("Give me my full reading", "Explain the rule behind my career reading", "What are my yogas?"):
        text = str(client.post("/v1/ask", json={**BODY, "question": q}).json())
        for banned in (r"\bs[h]?loka", r"\bverse \d", r"\bchapter \d", r"\bBPHS\b", r"\bPhaladeepika\b"):
            assert not re.search(banned, text, re.I), (q, banned)


# ---------- divisional charts and reports ----------

def test_VAR_001_guide_covers_every_implemented_chart_and_nothing_else():
    assert sorted(VARGAS) == sorted(VARGA_GUIDE) == ORDER
    for n in (27, 40, 45):
        with pytest.raises(ValueError):
            varga_sign(10, n)
    assert [VARGAS[n][0] for n in ORDER] == ["Rashi", "Hora", "Drekkana", "Chaturthamsa", "Saptamsa", "Navamsa", "Dasamsa", "Dvadasamsa",
                                             "Shodasamsa", "Vimshamsa", "Chaturvimshamsa", "Trimsamsa", "Shashtiamsa"]


@pytest.mark.parametrize("n", ORDER)
def test_VAR_002_distance_to_the_next_change_is_exact(n):
    step = Fraction(7, 13)
    lon = Fraction(1, 97)
    while lon < 360:
        behind, ahead = degrees_to_change(lon, n)
        here, tiny = varga_sign(lon, n), Fraction(1, 10**6)
        assert ahead > 0 and behind >= 0
        assert varga_sign((lon + ahead) % 360, n) != here and varga_sign((lon + ahead - tiny) % 360, n) == here
        assert varga_sign((lon - behind - tiny) % 360, n) != here and varga_sign((lon - behind) % 360, n) == here
        lon += step


def test_PDF_001_four_downloads_and_refusals():
    kundali = client.post("/v1/report.pdf", json=BODY)
    full = client.post("/v1/report.pdf", params={"kind": "comprehensive"}, json=BODY)
    ess = client.post("/v1/report.pdf", params={"kind": "essential"}, json=BODY)
    one = client.post("/v1/report.pdf", params={"varga": 10}, json=BODY)
    for r, name in ((kundali, "Janma-Kundali.pdf"), (full, "Janma-Patrika-Comprehensive.pdf"), (ess, "Janma-Patrika-Essential.pdf"), (one, "Janma-Patrika-D10.pdf")):
        assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content[:5] == b"%PDF-"
        assert f'filename="{name}"' in r.headers["content-disposition"] and r.headers["cache-control"] == "no-store"
    assert client.post("/v1/report.pdf", params={"kind": "deluxe"}, json=BODY).status_code == 422
    assert client.post("/v1/report.pdf", params={"paper": "legal"}, json=BODY).status_code == 422
    for n in (27, 40, 45, 5):
        assert client.post("/v1/report.pdf", params={"varga": n}, json=BODY).status_code == 422


@pytest.mark.parametrize("paper,size", [("letter", (792, 612)), ("a4", (842, 595))])
def test_KUN_001_kundali_is_one_landscape_page_on_either_paper(paper, size):
    from pypdf import PdfReader
    reader = PdfReader(BytesIO(client.post("/v1/report.pdf", params={"paper": paper}, json=BODY).content))
    assert len(reader.pages) == 1
    box = reader.pages[0].mediabox
    assert (round(float(box.width)), round(float(box.height))) == size and box.width > box.height
    fonts = {str(f.get_object().get("/BaseFont")) for f in reader.pages[0]["/Resources"]["/Font"].values()}
    assert any("SourceSerif4-Regular" in f for f in fonts) and any("SourceSerif4-Semibold" in f for f in fonts)


def test_KUN_002_kundali_shows_exactly_what_the_application_shows(chart):
    text = _pdf_text(client.post("/v1/report.pdf", json=BODY).content)[0]
    rec, run = chart["record"], chart["running"]
    for needed in ("JANMA RASHI KUNDALI", "Rāśi Chart", "Sidereal Vedic Astrology", "Date of birth January 15, 1990", "6.30 am", "Bengaluru, India",
                   "Lahiri (Chitrapaksha)", "PLANETARY POSITIONS", "VIMSHOTTARI MAHADASHA", "ANTARDASHA IN RAHU MAHADASHA", "CURRENT MAHADASHA",
                   "CURRENT ANTARDASHA", "MOON DETAILS", "LAGNA DETAILS", "LEGEND", "Whole sign houses", "Mean Rahu and Ketu", "Developed by Supriya Rajeev"):
        assert needed in text, needed
    short = lambda dms: dms.split("'")[0] + "′"
    lg = rec["lagna"]
    assert f"Lagna {lg['rashi']} {short(lg['degrees_in_rashi_dms'])} {lg['nakshatra']} ({lg['pada']})" in text
    abbr = {"Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me", "Jupiter": "Ju", "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke"}
    for name, g in rec["grahas"].items():
        retro = g["retrograde"] and name not in ("Rahu", "Ketu")
        row = f"{name}{' (R)' if retro else ''} {g['rashi']} {short(g['degrees_in_rashi_dms'])} {g['nakshatra']} ({g['pada']})"
        assert row in text, row                                                       # the table
        assert f"{abbr[name]}{'(R)' if retro else ''} {short(g['degrees_in_rashi_dms'])}" in text, name      # the chart itself
    assert "Venus (R) Makara 07°14′" in text and "Rahu Makara 23°59′" in text and "Ketu Karka 23°59′" in text
    from jyotisha import reading as R
    assert f"{R.day(run['mahadasha']['start'])} to {R.day(run['mahadasha']['end'])}" in text
    assert f"{R.day(run['antardasha']['start'])} to {R.day(run['antardasha']['end'])}" in text and text.count("remaining") == 2
    mds = [m for m in chart["dasha"]["mahadashas"] if m["end"] > chart["dasha"]["birth"]]
    assert len(mds) == 9 and "Venus January 15, 1990 January 2, 2003 12y 11m 17d left" in text
    for m in mds[1:]:
        assert f"{m['lord']} {R.day(m['start'])} {R.day(m['end'])} {m['years']} years" in text, m["lord"]
    for a, b in zip(mds, mds[1:]):
        assert a["end"] == b["start"]                                                 # no gap and no overlap
    cur = next(m for m in mds if m["start"] == run["mahadasha"]["start"])
    assert len(cur["antardashas"]) == 9 and cur["antardashas"][0]["start"] == cur["start"] and cur["antardashas"][-1]["end"] == cur["end"]
    for a in cur["antardashas"]:
        assert f"{a['lord']} {R.day(a['start'])} {R.day(a['end'])}" in text, a["lord"]
    assert "Rahu January 2, 2026 September 14, 2028 2y 8m 12d" in text


def test_KUN_003_current_period_follows_the_date_of_preparation(chart):
    from datetime import datetime, timezone
    from jyotisha.birth import BirthInput
    from jyotisha.chart import build_bundle
    from jyotisha.report import build_kundali
    from datetime import date, time
    birth = BirthInput(date(1990, 1, 15), time(6, 30), 12.9716, 77.5946, "Bengaluru, India", "Asia/Kolkata", None)
    early = _pdf_text(build_kundali(build_bundle(birth, now=datetime(2010, 6, 1, tzinfo=timezone.utc)), datetime(2010, 6, 1, tzinfo=timezone.utc)))[0]
    assert "ANTARDASHA IN MOON MAHADASHA" in early and "Prepared June 1, 2010" in early and "ANTARDASHA IN RAHU" not in early


def test_PDF_002_comprehensive_report_holds_every_chart_with_matching_placements(chart):
    from pypdf import PdfReader
    content = client.post("/v1/report.pdf", params={"kind": "comprehensive"}, json=BODY).content
    reader = PdfReader(BytesIO(content))
    pages = _pdf_text(content)
    text = " ".join(pages)
    assert 14 <= len(pages) <= 38
    assert all(len(p) > 250 for p in pages), [len(p) for p in pages]                 # no empty or near empty page
    outline = [o.title for o in reader.outline if not isinstance(o, list)] + [o.title for grp in reader.outline if isinstance(grp, list) for o in grp]
    for n in ORDER:
        assert f"D{n}  {VARGAS[n][0]}" in outline or f"D{n} {VARGAS[n][0]}" in " ".join(outline), n
        sanskrit, english, examines, relation, _ = VARGA_GUIDE[n]
        assert sanskrit in text and english in text and examines in text, n
    for needed in ("Contents", "Birth identity", "Planetary positions", "Vimshottari Dasha", "Divisional charts", "Sixteen areas of life", "Method and limits",
                   "Comprehensive Janma Patrika", "Yogas in your chart", "Technical appendix", "Evidence for each area of life", "Evidence for each yoga", "Understanding your horoscope", "YOUR NATURAL STRENGTHS", "Your current and upcoming life periods", "Words used in this report", "Details are under", "LIFE PHASES, TURNING POINTS & TIMING", "PyJHora", "selected subset of the classical sixteen", "Born January 15, 1990, 6.30 am, Bengaluru, India", "Developed by Supriya Rajeev", "Purva Phalguni, Pada 2, lord Venus",
                   "D27, D40 and D45 are not implemented", "Unless the birth time is exact to the minute", "What it examines.", "Relation to the birth chart.",
                   "How it is calculated.", "Birth time."):
        assert needed in text, needed
    # The glance table lists every point in every chart. Each cell must equal the engine's placement.
    short = ["Mes", "Vrs", "Mit", "Kar", "Sim", "Kan", "Tul", "Vrc", "Dha", "Mak", "Kum", "Mee"]
    for point in ("Lagna", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        want = " ".join([point] + [short[chart["vargas"][str(n)]["placements"][point] - 1] for n in ORDER])
        assert want in text, want
    assert [f"Page {i}" in p for i, p in enumerate(pages, 1)] == [True] * len(pages)
    fonts = {str(f.get("/BaseFont")) for pg in reader.pages for f in [x.get_object() for x in pg["/Resources"]["/Font"].values()]}
    assert any("SourceSerif4-Regular" in f for f in fonts) and any("SourceSerif4-Semibold" in f for f in fonts)


def test_PDF_003_essential_report_is_a_personal_reading_in_four_parts():
    pages = _pdf_text(client.post("/v1/report.pdf", params={"kind": "essential"}, json=BODY).content)
    text = " ".join(pages)
    assert len(pages) in (4, 5)
    for needed in ("Essential Janma Patrika", "Birth identity", "Rāśi and Navamsa charts", "BIRTH CHART", "In simple words".upper(), "Dhanu (Sagittarius) 26°08'20.61\"", "Simha (Leo)", "Purva Phalguni, Pada 2, lord Venus",
                   "Understanding your horoscope", "YOUR OVERALL NATURE", "YOUR NATURAL STRENGTHS", "WHAT MAY REQUIRE GREATER EFFORT", "WHAT MAKES YOUR CHART DISTINCTIVE", "YOUR CURRENT LIFE CHAPTER",
                   "Your life areas", "Your current and upcoming life periods", "YOUR CURRENT MAJOR PERIOD", "YOUR CURRENT SUB PERIOD", "WHAT THIS COMBINATION MEANS", "WHAT TO PAY ATTENTION TO", "UPCOMING TRANSITION", "Today"):
        assert needed in text, needed
    for moved in ("Planetary positions", "Vimshottari Dasha, the full sequence", "D60", "The traditional reasoning", "MAHADASHA · MAJOR PERIOD", "Combust", "Retrograde"):
        assert moved not in text, moved                                              # reference tables live in the Comprehensive report and on the website
    for label in ("Self, Health & Vitality", "Parents & Family", "Spirituality & Inner Growth"):
        assert label in text, label
    assert text.count("These readings reflect traditional Jyotisha interpretations") == 1
    body = " ".join(pages[1:])
    assert len(re.findall(r"\b\d{1,2}(?:st|nd|rd|th) house\b", body)) == 0 and len(re.findall(r"\d+°", body)) == 0      # no placement narration after page 1


@pytest.mark.parametrize("n", ORDER)
def test_PDF_004_each_chart_can_be_downloaded_alone(n, chart):
    pages = _pdf_text(client.post("/v1/report.pdf", params={"varga": n}, json=BODY).content)
    assert len(pages) == 1
    text = pages[0]
    lagna = RASHIS[chart["vargas"][str(n)]["placements"]["Lagna"] - 1][0]
    assert f"{VARGAS[n][0]} chart" in text and VARGA_GUIDE[n][0] in text and f"Lagna {lagna}" in text
    assert "Clock figures use the average of one degree of Lagna every 4 minutes." in text and "Birth identity".upper() in text


def test_PDF_005_report_differs_by_birth_and_never_reuses_another_chart():
    other = {**BODY, "birth_date": "1990-01-01", "birth_time": "12:00:00", "latitude": 13.0827, "longitude": 80.2707, "place_name": "Chennai, India"}
    a = " ".join(_pdf_text(client.post("/v1/report.pdf", params={"kind": "essential"}, json=BODY).content))
    b = " ".join(_pdf_text(client.post("/v1/report.pdf", params={"kind": "essential"}, json=other).content))
    assert "Bengaluru" in a and "Bengaluru" not in b and "Chennai, India" in b and "Purva Phalguni, Pada 2" not in b


def test_PDF_006_page_offers_all_three_downloads():
    js = (WEB / "app.js").read_text()
    for gone in ("Download Kundali (PDF)", "This chart only, D", "Download your birth chart", "Print this page"):
        assert gone not in js, gone                                    # one place for files. No direct download elsewhere
    for needed in ("View downloads", "Your PDF reports", "Traditional Janma Kundali", "Essential Janma Patrika", "Comprehensive Janma Patrika",
                   "Download all three (ZIP)", '"?varga=" + n', '"&paper=" + paperSize()', "US Letter", "A4",
                   "Janma-Kundali.pdf", "Janma-Patrika-Essential.pdf", "Janma-Patrika-Comprehensive.pdf"):
        assert needed in js, needed


def test_REL_001_page_files_are_revalidated_so_a_new_release_shows_at_once():
    for path in ("/", "/static/app.js", "/static/styles.css"):
        r = client.get(path)
        assert r.headers["cache-control"] == "no-cache", path
    js = client.get("/static/app.js")
    assert client.get("/static/app.js", headers={"If-None-Match": js.headers["etag"]}).status_code == 304
    assert "immutable" in client.get("/static/fonts/source-serif-4-latin-wght-normal.woff2").headers["cache-control"]


# ---------- plain language, yoga audit, export integrity (version 0.7.0) ----------

TERMS = ["Rashi", "Lagna", "Nakshatra", "Pada", "Graha", "Bhava", "House lord", "Dispositor", "Drishti", "Conjunction", "Exaltation", "Debilitation",
         "Retrograde", "Combustion", "Yoga", "Mahadasha", "Antardasha", "Pratyantardasha", "Varga", "Navamsa", "Ayanamsha", "Rahu and Ketu"]


def test_PLN_001_glossary_has_every_term_in_plain_words_tied_to_this_chart(chart):
    g = chart["glossary"]
    assert [x["term"] for x in g] == TERMS
    tabs = {"dashboard", "kundli", "planets", "dasha", "areas", "settings"}
    for x in g:
        assert x["plain"].count(".") >= 1 and len(x["plain"]) < 170 and x["traditional"] and x["in_your_chart"] and x["tab"] in tabs, x["term"]
    by = {x["term"]: x for x in g}
    assert "Dhanu" in by["Lagna"]["in_your_chart"] and "Purva Phalguni" in by["Nakshatra"]["in_your_chart"] and "Pada 2" in by["Pada"]["in_your_chart"]
    assert "Jupiter is your Lagna lord" in by["House lord"]["in_your_chart"] and "Rahu Mahadasha" in by["Mahadasha"]["in_your_chart"]
    assert "Mercury, Jupiter, Venus" in by["Retrograde"]["in_your_chart"] and "Vrishchika" in by["Navamsa"]["in_your_chart"]


def test_PLN_002_every_planet_is_explained_simply_before_any_technical_detail(chart):
    for name, prof in chart["profiles"].items():
        cards = prof["simple"]
        if name != "Lagna":
            assert cards[0]["heading"] == "What this means in your life" and cards[0]["text"] == chart["interpretation"]["planets"][name] and "house" not in cards[0]["text"], name
            cards = cards[1:]
        prof = {**prof, "simple": cards}
        heads = [c["heading"] for c in prof["simple"]]
        assert heads[0] == "In simple words" and heads[1] == "In your chart" and heads[-1] == "What else needs to be considered", name
        assert prof["simple"][1]["text"].count("house") >= 1, name
    sat = {c["heading"]: c["text"] for c in chart["profiles"]["Saturn"]["simple"]}
    assert "Saturn is in Dhanu, in your 1st house" in sat["In your chart"] and "does not say that anything happened or will happen" in sat["A practical example"]
    assert "combustion" in sat["What else needs to be considered"]


def test_PLN_003_each_life_area_opens_with_a_beginner_introduction_and_an_illustration():
    seen, takes = set(), set()
    jargon = re.compile(r"\b(bhava|dispositor|kendra|trikona|dusthana|upachaya|karaka|drishti|graha|Lagna)\b")
    for key in [a["key"] for a in client.post("/v1/areas", json=BODY).json()["areas"]]:
        if key == "timing":
            continue
        m = client.post("/v1/area", json={**BODY, "area": key}).json()["main"]
        assert m["represents"] not in seen and m["takeaway"] not in takes, key              # no two areas share an introduction or a takeaway
        seen.add(m["represents"]); takes.add(m["takeaway"])
        assert not jargon.search(m["represents"] + " ".join(m["suggests"]) + m["takeaway"]), (key, jargon.search(" ".join(m["suggests"])))
        assert len(m["represents"].split()) <= 30 and not m["represents"].startswith("This area is about")
        assert not any(w in m["takeaway"] for w in ("will ", "guarantee", "certain to")), key   # tendency, never a promise
    love = client.post("/v1/area", json={**BODY, "area": "love"}).json()["main"]
    marriage = client.post("/v1/area", json={**BODY, "area": "marriage"}).json()["main"]
    assert "Romance" in love["represents"] and "Marriage" in marriage["represents"]
    assert "romance and how affection is given and returned" in " ".join(love["reasoning"][0]["points"]) and "lasting, committed partnership" in " ".join(marriage["reasoning"][0]["points"])
    assert love["suggests"] != marriage["suggests"]


def test_PLN_004_dasha_levels_are_explained_without_calling_a_period_good_or_bad(chart):
    cards = {c["heading"]: c["text"] for c in chart["dasha_simple"]["cards"]}
    assert list(cards) == ["What a Dasha is", "How the three levels work together", "What is happening in your chart", "Upcoming changes"]
    assert "Rahu sits in Makara in your 2nd house" in cards["What is happening in your chart"] and "Neither period is good or bad" in cards["What is happening in your chart"]
    assert "September 14, 2028" in cards["Upcoming changes"] and "365.25" in cards["Upcoming changes"] and "UTC" in cards["Upcoming changes"]


@pytest.mark.parametrize("question,topic,needle", [
    ("Explain my birth chart in simple English", "simple", "You were born with Dhanu rising"),
    ("What does my Nakshatra mean?", "nakshatra", "Purva Phalguni, Pada 2, ruled by Venus"),
    ("Why is Jupiter important in my chart?", "planet:Jupiter", "Jupiter sits in Mithuna in your 7th house"),
    ("What does my current Dasha mean in everyday terms?", "dasha", "Vimshottari Dasha is a traditional system"),
    ("How does my chart relate to my career?", "career", "career"),
    ("Which yogas are actually present?", "yogas", "4 combinations are established in your chart"),
    ("Explain the relationship between my 10th house and career.", "career", "10th"),
])
def test_ASK_004_beginner_and_advanced_questions(question, topic, needle):
    j = client.post("/v1/ask", json={**BODY, "question": question}).json()
    assert j["topic"] == topic, (question, j["topic"])
    assert needle in j["direct_answer"] + " " + " ".join(p for b in j["plain_answer"] for p in b["points"]), question


def test_ASK_005_technical_and_simple_follow_ups_keep_the_subject():
    tech = client.post("/v1/ask", json={**BODY, "question": "Give me the technical interpretation", "context_topic": "career"}).json()
    assert tech["topic"] == "career" and tech["depth"] == "expert"
    simple = client.post("/v1/ask", json={**BODY, "question": "Explain this simply", "context_topic": "planet:Saturn"}).json()
    assert simple["topic"] == "planet:Saturn" and simple["depth"] == "simple"
    assert client.post("/v1/ask", json={**BODY, "question": "Give me the technical interpretation"}).json()["topic"] == "clarify"


def test_YOG_001_audit_lists_every_rule_with_conditions_and_agrees_with_the_engine(chart):
    audit = chart["yogas"]
    statuses = {"Established under the selected rule", "Partially met", "Not established", "Not evaluated"}
    assert len(audit) == 14 and {y["status"] for y in audit} <= statuses
    assert not any("fully established" in str(y).lower() for y in audit)
    fired = {r["rule_id"] for r in chart["rules"]}
    for y in audit:
        if y["status"] == "Not evaluated":
            assert y["rule_id"] == "NEECHA_BHANGA" and not y["conditions"] and "No rule is implemented" in y["source"]
            continue
        met = any(c["met"] for c in y["conditions"]) if y["any_one_suffices"] else all(c["met"] for c in y["conditions"])
        assert met == (y["rule_id"] in fired), y["name"]
        assert (y["status"] == "Established under the selected rule") <= met
        assert y["rule"] and y["source"].startswith(y["rule_id"]) and "not yet verified" in y["source"]
        assert y["status"] == "Established under the selected rule" or y["deciding"], y["name"]
    by = {y["name"]: y for y in audit}
    assert by["Raja Yoga"]["status"] == "Established under the selected rule"
    dhana = by["Dhana Yoga"]
    assert dhana["status"] == "Established under the selected rule" and "Any two of the lords" in dhana["rule"] and "Not all four need be linked" in dhana["rule"]
    assert any("Venus is combust" in m for m in dhana["modifiers"]) and "Venus" in dhana["planets"] and dhana["functional_role"]
    vip = by["Viparita Raja Yoga"]
    assert vip["any_one_suffices"] and [c["label"] for c in vip["conditions"]] == ["Form absent", "Form absent", "Form present"]
    assert "Vimala. The 12th lord Mars" in vip["conditions"][2]["text"] and "One form is enough under the rule selected here" in vip["rule"]
    assert by["Budhaditya Yoga"]["status"] == "Not established"
    hamsa = by["Hamsa Yoga"]
    assert hamsa["status"] == "Partially met" and [c["met"] for c in hamsa["conditions"]] == [False, True] and "enemy's sign" in hamsa["deciding"]
    assert by["Parivartana Yoga"]["kind"] == "named yoga" and by["Well placed Lagna lord"]["kind"] == "placement strength"


def test_YOG_002_audit_never_disagrees_with_the_engine_over_many_charts():
    import random
    from datetime import date, time, timedelta
    from jyotisha import guide
    from jyotisha.birth import BirthInput
    from jyotisha.chart import build_bundle
    random.seed(11)
    seen = set()
    for _ in range(60):
        d = date(1930, 1, 1) + timedelta(days=random.randrange(0, 33000))
        b = build_bundle(BirthInput(d, time(random.randrange(24), random.randrange(60)), 12.9716, 77.5946, "x", "Asia/Kolkata", None))
        for y in guide.yoga_audit(b):                                                       # raises if the audit and the engine differ
            seen.add(y["status"])
        assert len(guide.glossary(b)) == 22
    assert seen == {"Established under the selected rule", "Partially met", "Not established", "Not evaluated"}


def test_EXP_001_all_three_reports_and_the_zip_carry_one_fingerprint_and_one_set_of_values(chart):
    import zipfile
    fp = chart["record"]["fingerprint"][:16]
    z = client.post("/v1/reports.zip", json=BODY)
    assert z.status_code == 200 and z.headers["content-type"] == "application/zip" and z.headers["x-report-fingerprint"] == fp
    assert 'filename="Janma-Patrika-Reports.zip"' in z.headers["content-disposition"] and z.headers["cache-control"] == "no-store"
    files = zipfile.ZipFile(BytesIO(z.content))
    assert sorted(files.namelist()) == ["Janma-Kundali.pdf", "Janma-Patrika-Comprehensive.pdf", "Janma-Patrika-Essential.pdf"]
    for kind, name in (("kundali", "Janma-Kundali.pdf"), ("essential", "Janma-Patrika-Essential.pdf"), ("comprehensive", "Janma-Patrika-Comprehensive.pdf")):
        r = client.post("/v1/report.pdf", params={"kind": kind}, json=BODY)
        pages = _pdf_text(r.content)
        assert r.headers["x-report-fingerprint"] == fp and int(r.headers["x-report-pages"]) == len(pages)
        for text in (" ".join(pages), " ".join(_pdf_text(files.read(name)))):
            assert fp in text, kind
            for g in chart["record"]["grahas"].values():
                assert kind == "essential" or g["degrees_in_rashi_dms"].split("'")[0] in text, kind       # the Essential report no longer carries the positions table
            assert "Purva Phalguni" in text and "26°08" in text and "September 14, 2028" in text, kind


def test_EXP_002_a_report_is_refused_when_its_data_disagrees_with_the_calculation():
    import copy
    from datetime import date, datetime, time, timezone
    from jyotisha.birth import BirthInput
    from jyotisha.chart import build_bundle
    from jyotisha.report import ExportMismatch, build_kundali, verify_export
    good = build_bundle(BirthInput(date(1990, 1, 15), time(6, 30), 12.9716, 77.5946, "Bengaluru, India", "Asia/Kolkata", None))
    verify_export(good)
    for change in (lambda b: b["vargas"]["1"]["placements"].__setitem__("Venus", 9),          # a planet moved to another sign
                   lambda b: b["vargas"]["9"]["placements"].__setitem__("Moon", 1),
                   lambda b: b["record"]["birth_identity"].__setitem__("nakshatra_pada", 3),
                   lambda b: b["dasha"]["mahadashas"][3].__setitem__("end", "2026-01-05T00:00:00+00:00")):
        bad = copy.deepcopy(good)
        change(bad)
        with pytest.raises(ExportMismatch):
            verify_export(bad)
    assert build_kundali(good, datetime(2026, 12, 9, tzinfo=timezone.utc))[:5] == b"%PDF-"


def test_EXP_003_fingerprint_changes_with_every_material_setting():
    seen = set()
    for extra in ({}, {"config": {"node_type": "true"}}, {"config": {"ayanamsha": "raman"}}, {"birth_time": "06:31:00"}, {"latitude": 12.98}, {"birth_date": "1990-01-16"}):
        seen.add(client.post("/v1/chart", json={**BODY, **extra}).json()["record"]["fingerprint"])
    assert len(seen) == 6
    assert client.post("/v1/chart", json=BODY).json()["record"]["fingerprint"] == client.post("/v1/chart", json=BODY).json()["record"]["fingerprint"]


# ---------- canonical taxonomy, timing area, Dasha display (version 0.8.0) ----------

CANON = [("self_health_vitality", "Self, Health & Vitality"), ("career_profession_purpose", "Career, Profession & Purpose"),
         ("wealth_income_stability", "Wealth, Income & Financial Stability"), ("marriage_partnership", "Marriage & Partnership"),
         ("love_relationships", "Love & Relationships"), ("children_progeny", "Children & Progeny"), ("education_knowledge", "Education, Knowledge & Intelligence"),
         ("home_property_assets", "Home, Property & Assets"), ("parents_family", "Parents & Family"), ("siblings_courage", "Siblings, Courage & Initiative"),
         ("friends_networks_gains", "Friends, Networks & Social Gains"), ("fortune_dharma", "Fortune, Dharma & Opportunities"),
         ("challenges_recovery", "Challenges, Obstacles & Recovery"), ("foreign_travel_settlement", "Travel, Foreign Connections & Settlement"),
         ("spirituality_inner_growth", "Spirituality & Inner Growth"), ("life_phases_timing", "Life Phases, Turning Points & Timing")]


def test_TAX_001_one_canonical_list_in_the_same_order_everywhere(chart):
    from jyotisha import taxonomy
    from jyotisha.consult import AREAS
    assert [(a[0], a[2]) for a in taxonomy.LIFE_AREAS] == CANON
    assert [(a["id"], a["label"]) for a in client.get("/v1/topics").json()["areas"]] == CANON
    assert [(a["id"], a["label"]) for a in client.post("/v1/areas", json=BODY).json()["areas"]] == CANON
    assert [(v["id"], v["label"]) for v in AREAS.values()] == CANON[:-1]                     # the engine derives its fifteen from the same list
    full = client.post("/v1/ask", json={**BODY, "question": "Give me my full reading"}).json()
    heads = [b["heading"].rsplit(" (", 1)[0] for b in full["plain_answer"][5:20]]
    assert heads == [label for _, label in CANON[:-1]]
    text = " ".join(_pdf_text(client.post("/v1/report.pdf", params={"kind": "comprehensive"}, json=BODY).content))
    at = [text.index(label.upper()) for _, label in CANON]
    assert at == sorted(at)                                                                # the report prints them in the same order
    src = Path(taxonomy.__file__).parent
    for name in ("consult.py", "guide.py", "report.py", "api.py", "web/app.js"):
        body = (src / name).read_text()
        assert "Career, Profession & Purpose" not in body and "Marriage & Partnership" not in body, name    # labels live in one file only
    assert chart["versions"] == taxonomy.versions() and chart["versions"]["taxonomy"] == "2"
    assert "Health, wealth, career, marriage, education, family, spirituality and more" in client.get("/v1/topics").json().get("homepage_line", taxonomy.HOMEPAGE_LINE)


def test_TAX_002_older_names_and_engine_keys_still_open_the_same_area():
    for name, want in (("career_profession_purpose", "career_profession_purpose"), ("career", "career_profession_purpose"), ("higher_education", "education_knowledge"),
                       ("education", "education_knowledge"), ("obstacles", "challenges_recovery"), ("timing", "life_phases_timing"), ("life_phases_timing", "life_phases_timing")):
        r = client.post("/v1/area", json={**BODY, "area": name})
        assert r.status_code == 200 and r.json()["area_id"] == want, name
    j = client.post("/v1/ask", json={**BODY, "question": "What argues against this?", "context_topic": "career_profession_purpose"}).json()
    assert j["topic"] == "career" and j["area_id"] == "career_profession_purpose"


def test_TAX_003_assessment_labels_replace_the_old_ratings():
    allowed = {"Strong supporting indications", "Supporting indications", "Mixed indications", "Notable challenges or qualifications",
               "Insufficient evidence for a firm assessment", "Timing overview"}
    areas = client.post("/v1/areas", json=BODY).json()["areas"]
    assert {a["rating"] for a in areas} <= allowed
    text = str(client.post("/v1/ask", json={**BODY, "question": "Give me my full reading"}).json())
    for old in ("(Favourable)", "(Fairly favourable)", "(Mixed)", "(Needs more effort)", "(Unclear)"):
        assert old not in text, old


def test_TIM_001_timing_area_is_integrative_and_names_three_levels(chart):
    j = client.post("/v1/area", json={**BODY, "area": "life_phases_timing"}).json()
    heads = [b["heading"] for b in j["plain_answer"]]
    assert heads == ["The periods running now", "Areas given traditional emphasis now, and why", "What supports and what complicates these periods",
                     "Upcoming boundaries", "What the chart cannot tell you"]
    now = " ".join(j["plain_answer"][0]["points"])
    assert "Mahadasha, the major period. Rahu" in now and "Antardasha, the sub period. Rahu" in now and "Pratyantardasha, the sub sub period." in now
    emph = j["plain_answer"][1]["points"]
    assert emph == ["Wealth, Income & Financial Stability. Prominent now. Rahu sits in the 2nd house."] and all(". " in p for p in emph)
    assert "September 14, 2028" in " ".join(j["plain_answer"][3]["points"]) and "not the date of an event" in " ".join(j["plain_answer"][4]["points"])
    assert "They mark emphasis, not events." in j["direct_answer"]


def test_TIM_002_each_area_gives_dated_timing_only_where_the_periods_support_it():
    full = client.post("/v1/ask", json={**BODY, "question": "Give me my full reading"}).json()
    blocks = full["plain_answer"][5:20]
    assert len(blocks) == 15
    timed = [b["points"][1] for b in blocks if len(b["points"]) > 1]
    assert len(timed) == 15 and all(t.startswith(("This area is prominent in your life now.", "Your current period has some influence here", "Your current period does not especially emphasize this area.")) for t in timed)


@pytest.mark.parametrize("question,topic", [
    ("Will I settle abroad?", "foreign"), ("How will my career and finances develop during Rahu Mahadasha?", "career"),
    ("Tell me about debts and disputes", "obstacles"), ("What are the turning points in my life phases?", "timing"),
    ("Tell me about my research and intelligence", "education"), ("Who are my supporters and community?", "friends"),
])
def test_ASK_006_ordinary_questions_reach_the_canonical_areas(question, topic):
    j = client.post("/v1/ask", json={**BODY, "question": question}).json()
    assert j["topic"] == topic, (question, j["topic"])


def test_DAS_002_first_period_is_shown_from_the_birth_date_and_levels_are_named():
    late = {**BODY, "birth_date": "1990-01-15", "birth_time": "21:10:00", "latitude": 40.7128, "longitude": -74.006, "place_name": "New York, United States", "timezone_id": "America/New_York"}
    for kind in ("kundali", "comprehensive"):                                    # an evening birth west of Greenwich falls on the next day in UTC
        text = " ".join(_pdf_text(client.post("/v1/report.pdf", params={"kind": kind}, json=late).content))
        assert "January 15, 1990" in text
        first = re.search(r"(Venus|Sun|Moon|Mars|Rahu|Jupiter|Saturn|Mercury|Ketu) (January \d+, 1990) ", text)
        assert first and first.group(2) == "January 15, 1990", (kind, first and first.group(0))
    ess = " ".join(_pdf_text(client.post("/v1/report.pdf", params={"kind": "comprehensive"}, json=BODY).content))
    assert "Mahadasha, the major period" in ess and "Antardasha, the sub period" in ess and "Pratyantardasha, the sub sub period" in ess and "Current Dasha" not in ess


def test_REP_001_full_report_explains_a_fact_once_and_shows_no_empty_heading():
    text = " ".join(_pdf_text(client.post("/v1/report.pdf", params={"kind": "comprehensive"}, json=BODY).content))
    body = text[text.index("SELF, HEALTH & VITALITY"):text.index("LIFE PHASES, TURNING POINTS & TIMING")]
    appendix = text[text.rindex("Technical appendix"):]
    facts = re.findall(r"The \d+(?:st|nd|rd|th) house falls in \w+\. Its lord \w+ is at [^.]+\.", appendix)
    assert facts
    for fact in facts:
        assert appendix.count(fact) == 1 and fact not in body, fact                          # a house and its lord are set out once, and only in the appendix
    assert body.count("Overall assessment.") == 15 and "The traditional reasoning" not in body and not re.search(r"\d+(st|nd|rd|th) (house|lord)", body)      # the main reading carries no placements
    assert appendix.count("Details are under") >= 3 and appendix.count("The traditional reasoning") == 15 and appendix.count("Why it forms in your chart.") >= 1
    assert text.count("A house is judged first through its lord") == 1                    # shared principles printed once, after the areas
    assert text.count("These readings reflect traditional Jyotisha interpretations") == 1
    assert "An illustration." not in body and "explained under" not in body and "Tradition expects" not in text and "tradition would read" not in text
    assert not re.search(r"(Houses and their lords|Planetary placements and conditions|Supporting and qualifying influences|Divisional chart evidence|Dasha timing|Traditional principles behind this reading)\. *•", appendix)
    assert appendix.count("Traditional principles behind this reading.") == 15 and "Traditional principles behind this reading." not in body


# ---------- Essential report. Current planetary periods (version 0.8.2) ----------

def _essential_at(when, body=None):
    from datetime import date, time
    from jyotisha.birth import BirthInput
    from jyotisha.chart import build_bundle
    from jyotisha.report import build_pdf
    b = body or BODY
    y, m, d = map(int, b["birth_date"].split("-"))
    hh, mm = map(int, b["birth_time"].split(":")[:2])
    bundle = build_bundle(BirthInput(date(y, m, d), time(hh, mm), b["latitude"], b["longitude"], b["place_name"], b.get("timezone_id"), None), now=when)
    return bundle, " ".join(_pdf_text(build_pdf(bundle, when, "comprehensive")))      # the period tables moved to the Comprehensive report in 0.11.0


def test_ESS_001_current_periods_section_matches_the_engine_and_the_other_reports(chart):
    from jyotisha import reading as R
    ess = " ".join(_pdf_text(client.post("/v1/report.pdf", params={"kind": "comprehensive"}, json=BODY).content))
    full = " ".join(_pdf_text(client.post("/v1/report.pdf", params={"kind": "comprehensive"}, json=BODY).content))
    kun = " ".join(_pdf_text(client.post("/v1/report.pdf", json=BODY).content))
    run = chart["running"]
    part = ess[ess.rindex("Your Current Planetary Periods"):ess.rindex("Vimshottari Dasha, the full sequence")]
    for level in ("mahadasha", "antardasha", "pratyantardasha"):
        span = f"{R.day(run[level]['start'])} to {R.day(run[level]['end'])}"
        assert span in part, level                                                          # exact start and end of each level
    assert part.index("MAHADASHA · MAJOR PERIOD") < part.index("ANTARDASHA · SUB PERIOD") < part.index("PRATYANTARDASHA · SUB SUB PERIOD")
    assert "the date this report was generated" in part and part.count("remaining") == 3
    for other in (full, kun):                                                               # one set of dates everywhere
        assert R.day(run["mahadasha"]["end"]) in other and R.day(run["antardasha"]["end"]) in other
    assert "Rahu sits in the 2nd house in Makara" in part and "sign lord Saturn" in part and "shares its sign with Sun and Venus" in part
    assert "Life themes given emphasis." in part and "Wealth, Income & Financial Stability, because Rahu sits in the 2nd house" in part
    assert "They do not say what will happen." in part
    up = part[part.index("UPCOMING PERIODS"):]
    assert "Jupiter Antardasha September 14, 2028 February 8, 2031" in up and "Jupiter Mahadasha January 3, 2044 January 3, 2060" in up
    assert "Saturn Mahadasha" in up and "Mercury Mahadasha" in up and "Jupiter sits in Mithuna, an enemy's sign, in the 7th house" in up
    assert ess.count("Planetary positions") == 2                                             # once in the contents, once as the table. Never repeated


@pytest.mark.parametrize("when,md,ad", [("2010-06-01", "Moon", None), ("2022-03-01", "Mars", None), ("2030-01-01", "Rahu", "Jupiter"), ("2050-07-01", "Jupiter", None)])
def test_ESS_002_the_highlighted_period_follows_the_generation_date(when, md, ad):
    from datetime import datetime, timezone
    from jyotisha import reading as R
    now = datetime.fromisoformat(when).replace(tzinfo=timezone.utc)
    bundle, text = _essential_at(now)
    run = bundle["running"]
    assert run["mahadasha"]["lord"] == md and (ad is None or run["antardasha"]["lord"] == ad)
    part = text[text.rindex("Your Current Planetary Periods"):text.rindex("Vimshottari Dasha, the full sequence")]
    assert f"MAHADASHA · MAJOR PERIOD {md} " in part and f"to {R.day(run['mahadasha']['end'])}" in part
    assert f"ANTARDASHA · SUB PERIOD {run['antardasha']['lord']} " in part and f"As of {now.strftime('%B')} {now.day}, {now.year}" in part
    assert run["mahadasha"]["start"] <= now.isoformat() < run["mahadasha"]["end"] and run["antardasha"]["start"] <= now.isoformat() < run["antardasha"]["end"]


def test_ESS_003_a_boundary_instant_belongs_to_the_period_that_begins():
    from datetime import datetime, timedelta
    bundle, _ = _essential_at(datetime.fromisoformat("2026-12-10T00:00:00+00:00"))
    edge = datetime.fromisoformat(bundle["running"]["antardasha"]["end"])
    before, _t = _essential_at(edge - timedelta(seconds=1))
    at, text = _essential_at(edge)
    assert before["running"]["antardasha"]["lord"] == "Rahu" and at["running"]["antardasha"]["lord"] == "Jupiter"
    assert at["running"]["antardasha"]["start"] == before["running"]["antardasha"]["end"]     # no gap and no overlap at the boundary
    assert "ANTARDASHA · SUB PERIOD Jupiter" in text
    for m in at["dasha"]["mahadashas"]:
        ads = m["antardashas"]
        assert all(x["end"] == y["start"] for x, y in zip(ads, ads[1:]))


def test_ESS_004_a_different_birth_gets_its_own_periods():
    from datetime import datetime, timezone
    other = {**BODY, "birth_date": "1975-06-15", "birth_time": "10:20:00", "latitude": 13.0827, "longitude": 80.2707, "place_name": "Chennai, India"}
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    a, ta = _essential_at(now)
    b, tb = _essential_at(now, other)
    assert (a["running"]["mahadasha"]["lord"], a["running"]["antardasha"]["end"]) != (b["running"]["mahadasha"]["lord"], b["running"]["antardasha"]["end"])
    assert f"MAHADASHA · MAJOR PERIOD {b['running']['mahadasha']['lord']} " in tb and "Rahu sits in the 2nd house in Makara" not in tb
