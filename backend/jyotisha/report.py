"""Kundli report as a PDF. Built in memory from the chart bundle. Nothing is written to disk."""
from __future__ import annotations

from datetime import datetime
from io import BytesIO

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import reading as R
from .consult import _overview_answer
from .zodiac import RASHIS

INDIGO, GOLD, LINE, IVORY = colors.HexColor("#1f2a56"), colors.HexColor("#b08a4f"), colors.HexColor("#cfc6b2"), colors.HexColor("#f3e9d6")
ABBR = {"Lagna": "Asc", "Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me", "Jupiter": "Ju", "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke"}
# South Indian fixed layout. sign number -> (row, column), top left is 1, 1.
CELLS = {12: (1, 1), 1: (1, 2), 2: (1, 3), 3: (1, 4), 4: (2, 4), 5: (3, 4), 6: (4, 4), 7: (4, 3), 8: (4, 2), 9: (4, 1), 10: (3, 1), 11: (2, 1)}


def _chart(bundle: dict, varga: str, title: str, size: float = 230) -> Drawing:
    place = bundle["vargas"][varga]["placements"]
    retro = {n: g.get("retrograde") for n, g in bundle["record"]["grahas"].items()}
    d = Drawing(size, size)
    cell = size / 4
    by_sign: dict[int, list[str]] = {}
    for name, sign in place.items():
        tag = ABBR[name] + ("(R)" if retro.get(name) and name not in ("Rahu", "Ketu") else "")
        by_sign.setdefault(sign, []).append(tag)
    for sign, (row, col) in CELLS.items():
        x, y = (col - 1) * cell, size - row * cell
        is_lagna = place["Lagna"] == sign
        d.add(Rect(x, y, cell, cell, strokeColor=LINE, strokeWidth=0.7, fillColor=IVORY if is_lagna else colors.white))
        if is_lagna:
            d.add(Polygon([x + cell - 10, y + cell, x + cell, y + cell, x + cell, y + cell - 10], fillColor=GOLD, strokeColor=GOLD))
        d.add(String(x + 3, y + cell - 9, RASHIS[sign - 1][0].upper(), fontName="Helvetica", fontSize=5.5, fillColor=colors.HexColor("#6b6f85")))
        tags = by_sign.get(sign, [])
        lines = [" ".join(tags[i:i + 3]) for i in range(0, len(tags), 3)]
        for i, line in enumerate(lines):
            d.add(String(x + cell / 2, y + cell / 2 + (len(lines) - 1) * 5 - i * 11 - 4, line, fontName="Helvetica-Bold", fontSize=9,
                         fillColor=INDIGO, textAnchor="middle"))
    d.add(Rect(cell, cell, 2 * cell, 2 * cell, strokeColor=LINE, strokeWidth=0.7, fillColor=colors.HexColor("#faf6ee")))
    d.add(String(size / 2, size / 2 + 4, title, fontName="Times-Bold", fontSize=13, fillColor=INDIGO, textAnchor="middle"))
    d.add(String(size / 2, size / 2 - 10, "South Indian style", fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#6b6f85"), textAnchor="middle"))
    d.add(Rect(0, 0, size, size, strokeColor=INDIGO, strokeWidth=1.4, fillColor=None))
    return d


def build_pdf(bundle: dict, now: datetime) -> bytes:
    rec, c = bundle["record"], bundle["analysis"]
    ident, rt = rec["birth_identity"], rec["resolved_time"]
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], fontName="Times-Bold", fontSize=24, leading=30, textColor=INDIGO, spaceAfter=4)
    sub = ParagraphStyle("sub", parent=ss["Normal"], fontSize=9, textColor=colors.HexColor("#6b6f85"), alignment=TA_CENTER, spaceAfter=10)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Times-Bold", fontSize=14, textColor=INDIGO, spaceBefore=12, spaceAfter=6)
    h3 = ParagraphStyle("h3", parent=ss["Heading3"], fontName="Helvetica-Bold", fontSize=9, textColor=GOLD, spaceBefore=8, spaceAfter=3)
    body = ParagraphStyle("body", parent=ss["Normal"], fontSize=9.5, leading=13.5)
    small = ParagraphStyle("small", parent=body, fontSize=8, leading=11, textColor=colors.HexColor("#6b6f85"))

    def table(rows, widths, header=True):
        t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
        style = [("FONTSIZE", (0, 0), (-1, -1), 8.5), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                 ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
        if header:
            style += [("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("TEXTCOLOR", (0, 0), (-1, 0), INDIGO), ("BACKGROUND", (0, 0), (-1, 0), IVORY)]
        else:
            style += [("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#6b6f85"))]
        t.setStyle(TableStyle(style))
        return t

    def bullets(points):
        return ListFlowable([ListItem(Paragraph(p, body), leftIndent=10) for p in points], bulletType="bullet", bulletFontSize=6, leftIndent=12)

    story = [Paragraph("My Janma Patrika", h1), Paragraph("Kundli and reading. South Indian Parashari. Educational use.", sub)]

    hh, mm_ = rec["input"]["birth_time"][:5].split(":")
    clock = f"{int(hh) % 12 or 12}.{mm_} {'am' if int(hh) < 12 else 'pm'}"
    d = datetime.fromisoformat(rec["input"]["birth_date"])
    details = [
        ["Date of birth", f"{d.strftime('%B')} {d.day}, {d.year}"], ["Time of birth", f"{clock} local time"],
        ["Place of birth", rec["input"]["place_name"] or f"{rec['input']['latitude']}, {rec['input']['longitude']}"],
        ["Time zone", f"{rt['timezone_id']}, UTC{rt['utc_offset']} {rt['zone_abbreviation']}"],
        ["Rising sign (Lagna)", f"{ident['lagna']} ({ident['lagna_english']}) {ident['lagna_degrees']}"],
        ["Moon sign (Rashi)", f"{ident['janma_rashi']} ({ident['janma_rashi_english']})"],
        ["Birth star (Nakshatra)", f"{ident['janma_nakshatra']}, quarter {ident['nakshatra_pada']}, ruled by {ident['nakshatra_lord']}"],
    ]
    run = bundle["running"]
    if run:
        details.append(["Current period", f"{run['mahadasha']['lord']} main period, {run['antardasha']['lord']} sub period, until {R.day(run['antardasha']['end'])}"])
    story += [table(details, [45 * mm, 125 * mm], header=False), Spacer(1, 10)]

    charts = Table([[_chart(bundle, "1", "Rashi (D1)"), _chart(bundle, "9", "Navamsa (D9)")]], colWidths=[88 * mm, 88 * mm])
    charts.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story += [charts, Paragraph("The shaded box with the gold corner is the rising sign. Signs stay fixed. Meena is the top left box and the signs run clockwise. (R) marks a retrograde planet.", small)]

    story.append(Paragraph("Planetary positions", h2))
    rows = [["Planet", "Sign", "Degree", "Birth star", "Qtr", "House", "Strength", "For you", "Notes"]]
    lg = rec["lagna"]
    rows.append(["Lagna", lg["rashi"], lg["degrees_in_rashi_dms"], lg["nakshatra"], str(lg["pada"]), "1", "", "", ""])
    for n, g in rec["grahas"].items():
        e = c["planets"][n]
        notes = [x for x in ("Retrograde" if e.get("retrograde") else "", "Combust" if e.get("combust", {}).get("is_combust") else "",
                             "Vargottama" if e["vargottama"] else "") if x]
        rows.append([n, g["rashi"], g["degrees_in_rashi_dms"], g["nakshatra"], str(g["pada"]), str(g["house"]),
                     e["dignity"]["status"].capitalize(), e["functional"]["label"].capitalize(), Paragraph(", ".join(notes), small)])
    story.append(table(rows, [16 * mm, 21 * mm, 22 * mm, 29 * mm, 8 * mm, 11 * mm, 22 * mm, 31 * mm, 18 * mm]))
    story.append(Paragraph("Strength is by sign. For you is by the houses the planet rules for this rising sign. Combust means very close to the Sun. Vargottama means the same sign in both charts above.", small))

    story.append(PageBreak())
    story.append(Paragraph("Vimshottari Dasha periods", h2))
    bal = bundle["dasha"]["balance_at_birth"]["as_years_months_days"]
    story.append(Paragraph(f"Birth star {bundle['dasha']['birth_nakshatra']} set the first main period, {bundle['dasha']['starting_lord']}, with {bal[0]} years, {bal[1]} months and {bal[2]} days left at birth. Year length {bundle['dasha']['year_days']} days.", body))
    rows = [["Main period", "From", "To", "Age"]]
    for md in bundle["dasha"]["mahadashas"]:
        if md["end"] <= bundle["dasha"]["birth"]:
            continue
        rows.append([md["lord"] + (" (now)" if run and run["mahadasha"]["start"] == md["start"] else ""), R.day(max(md["start"], bundle["dasha"]["birth"])), R.day(md["end"]),
                     f"{R.age_at(bundle, md['start']):g} to {R.age_at(bundle, md['end']):g}"])
    story += [Spacer(1, 4), table(rows, [40 * mm, 45 * mm, 45 * mm, 35 * mm])]
    if run:
        story.append(Paragraph(f"Sub periods in the current {run['mahadasha']['lord']} main period", h3))
        cur = next(m for m in bundle["dasha"]["mahadashas"] if m["start"] == run["mahadasha"]["start"])
        rows = [["Sub period", "From", "To", "Age"]]
        for ad in cur["antardashas"]:
            rows.append([ad["lord"] + (" (now)" if ad["start"] == run["antardasha"]["start"] else ""), R.day(ad["start"]), R.day(ad["end"]),
                         f"{R.age_at(bundle, ad['start']):g} to {R.age_at(bundle, ad['end']):g}"])
        story.append(table(rows, [40 * mm, 45 * mm, 45 * mm, 35 * mm]))
    story.append(Paragraph("Dates are calculated period boundaries. They are not dates of events.", small))

    story.append(PageBreak())
    reading = _overview_answer(bundle, now)
    story += [Paragraph("Your reading in plain words", h2), Paragraph(reading["direct_answer"], body)]
    for blk in reading["plain_answer"]:
        story.append(KeepTogether([Paragraph(blk["heading"].upper(), h3), bullets(blk["points"])]))

    story += [Spacer(1, 14), Paragraph(
        f"Calculation. Sidereal zodiac, {rec['config']['ayanamsha'].capitalize()} ayanamsha {rec['ayanamsha_dms']}, {rec['config']['node_type']} node, whole sign houses, Swiss Ephemeris {rec['ephemeris']['library_version']}. "
        f"Fingerprint {rec['fingerprint'][:16]}. Prepared {now.strftime('%B')} {now.day}, {now.year}.", small),
        Paragraph("Astrology is a traditional system of interpretation. It is not scientifically established, and nothing here is a prediction, a guarantee, or medical, financial or legal advice. "
                  "The reading comes from a rule based engine and has not been reviewed by a practicing astrologer.", small)]

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                            title="My Janma Patrika", author="My Janma Patrika")

    def footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#6b6f85"))
        canvas.drawCentredString(A4[0] / 2, 8 * mm, f"My Janma Patrika  |  Educational Jyotisha application  |  Developed by Supriya Rajeev  |  Page {doc_.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
