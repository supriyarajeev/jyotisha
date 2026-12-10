"""Birth chart reports as PDF. Built in memory from the chart bundle. Nothing is written to disk.

Three reports share one design.
  essential       D1, D9, planetary positions, birth identity and the Vimshottari Dasha summary.
  comprehensive   Everything above, every divisional chart the engine implements, and the sixteen life areas.
  one chart       A single divisional chart with its purpose, placements and birth time limits.

Every sign placement is read from the same bundle the application shows. Nothing is recalculated here.
"""
from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

from . import guide
from . import reading as R
from .analysis import dignity_in_sign
from .consult import AREAS, AREA_PARTS, GENERAL_NOTE, YOGA_PARTS, _a, _timing_answer, area_main
from . import interpret
from .synthesis import PRINCIPLES
from .vargas import VARGA_GUIDE, VARGAS, degrees_to_change
from .zodiac import RASHIS

# The palette of the application. Midnight indigo, muted jade, antique gold, stone grey and a pale jade tint.
INDIGO, GOLD, LINE, TINT = colors.HexColor("#19283D"), colors.HexColor("#B29A69"), colors.HexColor("#C5CFD3"), colors.HexColor("#E6EFEE")
JADE, SLATE, STONE_SOFT = colors.HexColor("#326B68"), colors.HexColor("#5A6676"), colors.HexColor("#EEF2F3")

# Source Serif 4, the typeface of the application, embedded so that Sanskrit diacritics print correctly.
_FONTS = Path(__file__).parent / "fonts"
SERIF, SERIF_BOLD = "SourceSerif4", "SourceSerif4-Semibold"
for _name, _file in ((SERIF, "SourceSerif4-Regular.ttf"), (SERIF_BOLD, "SourceSerif4-Semibold.ttf")):
    if _name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(_name, str(_FONTS / _file)))
pdfmetrics.registerFontFamily(SERIF, normal=SERIF, bold=SERIF_BOLD, italic=SERIF, boldItalic=SERIF_BOLD)

ABBR = {"Lagna": "Lg", "Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me", "Jupiter": "Ju", "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke"}
POINTS = ["Lagna", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
SHORT = ["Mes", "Vrs", "Mit", "Kar", "Sim", "Kan", "Tul", "Vrc", "Dha", "Mak", "Kum", "Mee"]
# Fixed sign layout. sign number -> (row, column), top left is 1, 1.
CELLS = {12: (1, 1), 1: (1, 2), 2: (1, 3), 3: (1, 4), 4: (2, 4), 5: (3, 4), 6: (4, 4), 7: (4, 3), 8: (4, 2), 9: (4, 1), 10: (3, 1), 11: (2, 1)}
KINDS = {"essential": "Essential Janma Patrika", "comprehensive": "Comprehensive Janma Patrika"}
MINUTES_PER_DEGREE = 4          # the Lagna crosses 360 degrees in a day, so about one degree every four minutes on average

H1 = ParagraphStyle("h1", fontName=SERIF_BOLD, fontSize=26, leading=32, textColor=INDIGO, alignment=TA_CENTER, spaceAfter=2)
KICKER = ParagraphStyle("kicker", fontName=SERIF_BOLD, fontSize=8, leading=11, textColor=JADE, alignment=TA_CENTER, spaceAfter=3)
SUB = ParagraphStyle("sub", fontName=SERIF, fontSize=9.5, leading=13, textColor=SLATE, alignment=TA_CENTER, spaceAfter=12)
H2 = ParagraphStyle("h2", fontName=SERIF_BOLD, fontSize=15, leading=19, textColor=INDIGO, spaceBefore=10, spaceAfter=6)
H3 = ParagraphStyle("h3", fontName=SERIF_BOLD, fontSize=11.5, leading=15, textColor=INDIGO, spaceBefore=4, spaceAfter=1)
LABEL = ParagraphStyle("label", fontName=SERIF_BOLD, fontSize=7.8, leading=11, textColor=JADE, spaceBefore=7, spaceAfter=3)
BODY = ParagraphStyle("body", fontName=SERIF, fontSize=9.5, leading=13.5, textColor=INDIGO)
TIGHT = ParagraphStyle("tight", parent=BODY, fontSize=8.8, leading=12, spaceAfter=2.5)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8, leading=11, textColor=SLATE)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8, leading=10.5)
TOC1 = ParagraphStyle("toc1", fontName=SERIF_BOLD, fontSize=9.5, leading=15, textColor=INDIGO)
TOC2 = ParagraphStyle("toc2", fontName=SERIF, fontSize=9, leading=13, textColor=INDIGO, leftIndent=12)


import re as _re
# A sentence that states a chart fact, as opposed to one that explains it.
_FACT = _re.compile(r"lord \w+ (sits|is) in|significator \w+ (sits|is)|occupies the|aspects the|is combust|Yoga is present|In the \w+ chart")


class ExportMismatch(Exception):
    """The data about to be printed does not agree with the calculation record. Nothing is printed."""


def verify_export(bundle: dict) -> None:
    """Check the bundle against its own calculation record before any page is drawn.

    Every sign in every divisional chart is recomputed from the recorded longitudes with the engine's own rule and
    compared with what would be printed. The birth identity is compared with the Moon and the Lagna. The Dasha
    periods are checked for gaps and overlaps. Any difference stops the export.
    """
    from .vargas import varga_sign
    rec = bundle["record"]
    lon = {"Lagna": rec["lagna"]["longitude"], **{n: g["longitude"] for n, g in rec["grahas"].items()}}
    for n, v in bundle["vargas"].items():
        for point, sign in v["placements"].items():
            if point in lon and varga_sign(lon[point], int(n)) + 1 != sign:
                raise ExportMismatch(f"{point} in D{n}")
    for point in lon:
        src = rec["lagna"] if point == "Lagna" else rec["grahas"][point]
        if RASHIS[bundle["vargas"]["1"]["placements"][point] - 1][0] != src["rashi"]:
            raise ExportMismatch(f"{point} sign")
    ident, moon = rec["birth_identity"], rec["grahas"]["Moon"]
    if (ident["janma_rashi"], ident["janma_nakshatra"], ident["nakshatra_pada"], ident["lagna"]) != (moon["rashi"], moon["nakshatra"], moon["pada"], rec["lagna"]["rashi"]):
        raise ExportMismatch("birth identity")
    mds = bundle["dasha"]["mahadashas"]
    for a, b in zip(mds, mds[1:]):
        if a["end"] != b["start"]:
            raise ExportMismatch(f"Dasha boundary after {a['lord']}")
    for m in mds:
        ads = m.get("antardashas") or []
        if ads and (ads[0]["start"] != m["start"] or ads[-1]["end"] != m["end"] or any(x["end"] != y["start"] for x, y in zip(ads, ads[1:]))):
            raise ExportMismatch(f"Antardashas of {m['lord']}")
    if len(rec.get("fingerprint", "")) < 16:
        raise ExportMismatch("fingerprint")


def _upper(text: str) -> str:
    return text.upper()


def _table(rows, widths, header=True, size=8.5, pad=3):
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    style = [("FONTNAME", (0, 0), (-1, -1), SERIF), ("FONTSIZE", (0, 0), (-1, -1), size), ("TEXTCOLOR", (0, 0), (-1, -1), INDIGO),
             ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), pad), ("BOTTOMPADDING", (0, 0), (-1, -1), pad)]
    if header:
        style += [("FONTNAME", (0, 0), (-1, 0), SERIF_BOLD), ("BACKGROUND", (0, 0), (-1, 0), STONE_SOFT), ("LINEBELOW", (0, 0), (-1, 0), 0.8, INDIGO)]
    else:
        style += [("TEXTCOLOR", (0, 0), (0, -1), SLATE)]
    t.setStyle(TableStyle(style))
    return t


def _bullets(points):
    return ListFlowable([ListItem(Paragraph(p, BODY), leftIndent=10) for p in points], bulletType="bullet", start="•", bulletFontName=SERIF,
                        bulletFontSize=10, bulletColor=JADE, leftIndent=12)


def _heading(text: str, level: int = 0, style: ParagraphStyle = H2) -> Paragraph:
    """A heading that is also entered in the table of contents and the PDF outline."""
    p = Paragraph(text, style)
    p.toc = (level, text)
    return p


def _chart(bundle: dict, varga: str, title: str, size: float = 230) -> Drawing:
    """One chart in the fixed sign layout. Signs never move. The Lagna box is tinted and carries a corner mark."""
    place = bundle["vargas"][varga]["placements"]
    retro = {n: g.get("retrograde") for n, g in bundle["record"]["grahas"].items()}
    k = size / 230
    d = Drawing(size, size)
    cell = size / 4
    by_sign: dict[int, list[str]] = {}
    for name in POINTS:
        tag = ABBR[name] + ("(R)" if retro.get(name) and name not in ("Rahu", "Ketu") else "")
        by_sign.setdefault(place[name], []).append(tag)
    for sign, (row, col) in CELLS.items():
        x, y = (col - 1) * cell, size - row * cell
        is_lagna = place["Lagna"] == sign
        d.add(Rect(x, y, cell, cell, strokeColor=LINE, strokeWidth=0.7, fillColor=TINT if is_lagna else colors.white))
        if is_lagna:
            d.add(Polygon([x, y + cell, x + 11 * k, y + cell, x, y + cell - 11 * k], fillColor=JADE, strokeColor=JADE))
        d.add(String(x + (13 if is_lagna else 3) * k, y + cell - 9 * k, RASHIS[sign - 1][0].upper(), fontName=SERIF, fontSize=5.6 * k, fillColor=JADE if is_lagna else SLATE))
        if varga != "2":           # houses are not counted in the Hora
            d.add(String(x + cell - 3 * k, y + cell - 9 * k, str((sign - place["Lagna"]) % 12 + 1), fontName=SERIF_BOLD, fontSize=6.5 * k, fillColor=JADE, textAnchor="end"))
        tags = by_sign.get(sign, [])
        room, lines = int(cell / (9 * k * 0.54)), []          # characters that fit on one line of a sign box
        for tag in tags:
            if lines and len(lines[-1]) + 1 + len(tag) <= room:
                lines[-1] += " " + tag
            else:
                lines.append(tag)
        fs = min(9 * k, (cell - 11 * k) / (max(len(lines), 1) * 1.2))        # a crowded sign shrinks its text and never spills
        step = fs * 1.2
        top = y + (cell - 9 * k) / 2 + (len(lines) - 1) * step / 2 - fs * 0.35
        for i, line in enumerate(lines):
            d.add(String(x + cell / 2, top - i * step, line, fontName=SERIF_BOLD, fontSize=fs, fillColor=INDIGO, textAnchor="middle"))
    d.add(Rect(cell, cell, 2 * cell, 2 * cell, strokeColor=LINE, strokeWidth=0.7, fillColor=colors.white))
    mid = size / 2
    d.add(String(mid, mid + 14 * k, "BIRTH CHART" if varga == "1" else "DIVISIONAL CHART", fontName=SERIF_BOLD, fontSize=5.6 * k, fillColor=JADE, textAnchor="middle"))
    d.add(String(mid, mid - 2 * k, title, fontName=SERIF_BOLD, fontSize=(13 if len(title) < 14 else 10.5) * k, fillColor=INDIGO, textAnchor="middle"))
    d.add(Line(mid - 14 * k, mid - 9 * k, mid + 14 * k, mid - 9 * k, strokeColor=GOLD, strokeWidth=0.6))
    d.add(String(mid, mid - 20 * k, f"D{varga}  ·  Lagna {RASHIS[place['Lagna'] - 1][0]}", fontName=SERIF, fontSize=7 * k, fillColor=SLATE, textAnchor="middle"))
    d.add(Rect(0, 0, size, size, strokeColor=INDIGO, strokeWidth=1.1, fillColor=None))
    return d


def _clock(rec: dict) -> str:
    hh, mm_ = rec["input"]["birth_time"][:5].split(":")
    return f"{int(hh) % 12 or 12}.{mm_} {'am' if int(hh) < 12 else 'pm'}"


def _birth_line(rec: dict) -> str:
    place = rec["input"].get("place_name") or ""
    return f"Born {R.day(rec['input']['birth_date'])}, {_clock(rec)}" + (f", {place}" if place else "")


def _identity(bundle: dict, compact: bool = False) -> Table:
    rec = bundle["record"]
    ident, rt, run = rec["birth_identity"], rec["resolved_time"], bundle["running"]
    rows = [
        ["Date of birth", R.day(rec["input"]["birth_date"])], ["Time of birth", f"{_clock(rec)} local time"],
        ["Place of birth", rec["input"].get("place_name") or "Coordinates only"],
        ["Time zone", f"{rt['timezone_id']}, UTC{rt['utc_offset']} {rt['zone_abbreviation']}"],
        ["Lagna", f"{ident['lagna']} ({ident['lagna_english']}) {ident['lagna_degrees']}"],
        ["Janma Rāśi", f"{ident['janma_rashi']} ({ident['janma_rashi_english']})"],
        ["Janma Nakshatra", f"{ident['janma_nakshatra']}, Pada {ident['nakshatra_pada']}, lord {ident['nakshatra_lord']}"],
    ]
    if run and compact:
        rows.append(["Mahadasha and Antardasha", f"{run['mahadasha']['lord']} and {run['antardasha']['lord']}, until {R.day(run['antardasha']['end'])}"])
    elif run:
        rows.append(["Mahadasha, the major period", f"{run['mahadasha']['lord']}, until {R.day(run['mahadasha']['end'])}"])
        rows.append(["Antardasha, the sub period", f"{run['antardasha']['lord']}, until {R.day(run['antardasha']['end'])}"])
        if run.get("pratyantardasha"):
            rows.append(["Pratyantardasha, the sub sub period", f"{run['pratyantardasha']['lord']}, until {R.day(run['pratyantardasha']['end'])}"])
    return _table(rows, [58 * mm, 120 * mm], header=False, size=9)


def _positions(bundle: dict) -> list:
    rec, c = bundle["record"], bundle["analysis"]
    rows = [["Graha", "Rāśi", "Degree", "Nakshatra", "Pada", "House", "Dignity", "For this Lagna", "Notes"]]
    lg = rec["lagna"]
    rows.append(["Lagna", lg["rashi"], lg["degrees_in_rashi_dms"], lg["nakshatra"], str(lg["pada"]), "1", "", "", ""])
    for n, g in rec["grahas"].items():
        e = c["planets"][n]
        notes = [x for x in ("Retrograde" if e.get("retrograde") else "", "Combust" if e.get("combust", {}).get("is_combust") else "",
                             "Vargottama" if e["vargottama"] else "") if x]
        dignity = "" if e["dignity"]["status"] == "not assigned" else e["dignity"]["status"].capitalize()
        rows.append([n, g["rashi"], g["degrees_in_rashi_dms"], g["nakshatra"], str(g["pada"]), str(g["house"]), dignity,
                     e["functional"]["label"].capitalize(), Paragraph(", ".join(notes), CELL)])
    return [_table(rows, [15 * mm, 20 * mm, 21 * mm, 28 * mm, 10 * mm, 11 * mm, 23 * mm, 28 * mm, 22 * mm]),
            Paragraph("Dignity is by sign. For this Lagna is by the houses the planet rules. Combust means very close to the Sun. "
                      "Vargottama means the same sign in the birth chart and the Navamsa.", SMALL)]


def _dasha(bundle: dict) -> list:
    run, dasha = bundle["running"], bundle["dasha"]
    bal = dasha["balance_at_birth"]["as_years_months_days"]
    out = [Paragraph(f"The Moon's Nakshatra at birth, {dasha['birth_nakshatra']}, sets the first Mahadasha, {dasha['starting_lord']}, with {bal[0]} years, "
                     f"{bal[1]} months and {bal[2]} days left at birth. Year length {dasha['year_days']} days.", BODY), Spacer(1, 4)]
    rows = [["Mahadasha", "From", "To", "Age"]]
    for md in dasha["mahadashas"]:
        if md["end"] <= dasha["birth"]:
            continue
        rows.append([md["lord"] + (" (now)" if run and run["mahadasha"]["start"] == md["start"] else ""), (R.day(bundle["record"]["input"]["birth_date"]) if md["start"] < dasha["birth"] else R.day(md["start"])), R.day(md["end"]),
                     f"{R.age_at(bundle, md['start']):g} to {R.age_at(bundle, md['end']):g}"])
    out.append(_table(rows, [43 * mm, 48 * mm, 48 * mm, 39 * mm]))
    if run:
        cur = next(m for m in dasha["mahadashas"] if m["start"] == run["mahadasha"]["start"])
        rows = [["Antardasha", "From", "To", "Age"]]
        for ad in cur["antardashas"]:
            rows.append([ad["lord"] + (" (now)" if ad["start"] == run["antardasha"]["start"] else ""), R.day(ad["start"]), R.day(ad["end"]),
                         f"{R.age_at(bundle, ad['start']):g} to {R.age_at(bundle, ad['end']):g}"])
        out.append(KeepTogether([Paragraph(_upper(f"Antardashas in the current {run['mahadasha']['lord']} Mahadasha"), LABEL), _table(rows, [43 * mm, 48 * mm, 48 * mm, 39 * mm])]))
    out.append(Paragraph("Dates are calculated period boundaries. They are not dates of events.", SMALL))
    return out


def _ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _span(minutes: float) -> str:
    if minutes < 1.5:
        return "under 2 minutes"
    if minutes < 90:
        return f"about {round(minutes)} minutes"
    return f"about {minutes / 60:.1f} hours"


def lagna_margin(bundle: dict, n: int) -> dict:
    """How far the Lagna is from the points where its sign in chart Dn changes. Arc is exact. Clock time is an average."""
    behind, ahead = degrees_to_change(bundle["record"]["lagna"]["longitude"], n)
    return {"behind_deg": float(behind), "ahead_deg": float(ahead),
            "earlier_min": float(behind) * MINUTES_PER_DEGREE, "later_min": float(ahead) * MINUTES_PER_DEGREE}


def _varga_dignity(name: str, sign: int) -> str:
    if name == "Lagna":
        return ""
    status = dignity_in_sign(name, sign - 1)["status"]
    return "" if status == "not assigned" else status.capitalize()


def _varga_section(bundle: dict, n: int, level: int = 1, size: float = 176) -> list:
    """One divisional chart. The drawing, the placements beside the birth chart, what it is for and its birth time limit."""
    v, d1 = bundle["vargas"][str(n)], bundle["vargas"]["1"]["placements"]
    name, method = VARGAS[n][0], VARGAS[n][2]
    sanskrit, english, examines, relation, d1_house = VARGA_GUIDE[n]
    place, lagna = v["placements"], v["placements"]["Lagna"]
    hora = n == 2

    if hora:
        size = max(size, 226)                         # all ten points share two signs, so the Hora is drawn larger
    head = ["Graha", "Rāśi"] if n == 1 else ["Graha", "In D1", f"In D{n}"]
    rows = [head + (["Hora of"] if hora else ["House", "Dignity"])]
    for p in POINTS:
        row = [p, RASHIS[d1[p] - 1][0]] + ([] if n == 1 else [RASHIS[place[p] - 1][0]])
        row += ["Sun" if place[p] == 5 else "Moon"] if hora else [str((place[p] - lagna) % 12 + 1), _varga_dignity(p, place[p])]
        rows.append(row)
    widths = [18 * mm, 23 * mm, 23 * mm, 20 * mm] if hora else [18 * mm, 26 * mm, 14 * mm, 28 * mm] if n == 1 else [17 * mm, 21 * mm, 21 * mm, 11 * mm, 24 * mm]
    placements = _table(rows, widths, size=8, pad=2.2)

    same = [p for p in POINTS[1:] if place[p] == d1[p]] if n != 1 else []
    specific = []
    if d1_house and n != 1:
        lord = RASHIS[(d1["Lagna"] - 1 + d1_house - 1) % 12][2]
        ls = place[lord]
        if hora:
            specific.append(f"The {_ordinal(d1_house)} lord of the birth chart is {lord}. Here {lord} is in the {'Sun' if ls == 5 else 'Moon'}'s Hora.")
        else:
            dig = _varga_dignity(lord, ls)
            specific.append(f"The {_ordinal(d1_house)} lord of the birth chart is {lord}. Here {lord} is in {RASHIS[ls - 1][0]}"
                            + (f", {_a(dig.lower())}" if dig and n != 30 else "") + f", the {_ordinal((ls - lagna) % 12 + 1)} house from the {name} Lagna.")
    if same and not hora:
        specific.append(f"{', '.join(same)} {'holds' if len(same) == 1 else 'hold'} the same sign as in the birth chart"
                        + (", which is Vargottama." if n == 9 else "."))
    elif n not in (1, 2):
        specific.append("No planet holds the same sign as in the birth chart.")

    m = lagna_margin(bundle, n)
    if n == 1:
        timing = (f"The Lagna is {RASHIS[lagna - 1][0]}. It would change sign had the birth been {_span(m['earlier_min'])} earlier or {_span(m['later_min'])} later. "
                  "Planets change sign far more slowly, so their signs here are firm.")
    else:
        timing = (f"The {name} Lagna is {RASHIS[lagna - 1][0]}. It is {m['behind_deg']:.2f}° past one boundary and {m['ahead_deg']:.2f}° short of the next, "
                  f"so it would change had the birth been {_span(m['earlier_min'])} earlier or {_span(m['later_min'])} later.")
        if n == 60:
            timing += " Each part of this chart lasts about 2 minutes of clock time. Unless the birth time is exact to the minute, treat this Lagna and its houses as unconfirmed."
        elif n >= 16:
            timing += " This chart needs a birth time accurate to a few minutes. Treat its Lagna and houses with caution otherwise."
        elif hora:
            timing += " The planets' Horas do not depend on the birth minute."
        else:
            timing += " The planets' signs here are much less sensitive than the Lagna."
    timing += " Clock figures use the average of one degree of Lagna every 4 minutes."

    title = f"D{n}  {name}"
    top = Table([[_chart(bundle, str(n), name, size), placements]], colWidths=[size + 8 * mm, 178 * mm - size - 8 * mm])
    top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                             ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    text = [Paragraph(f"<b>What it examines.</b> {examines}", TIGHT),
            Paragraph(f"<b>Relation to the birth chart.</b> {relation} {' '.join(specific)}", TIGHT),
            Paragraph(f"<b>How it is calculated.</b> {method}", TIGHT),
            Paragraph(f"<b>Birth time.</b> {timing}", TIGHT)]
    return [KeepTogether([_heading(title, level, H3), Paragraph(f"{sanskrit}  ·  {english}  ·  {VARGAS[n][1]}", SMALL), Spacer(1, 4), top] + text), Spacer(1, 10)]


def _varga_summary(bundle: dict) -> list:
    order = sorted(VARGAS)
    rows = [["Graha"] + [f"D{n}" for n in order]]
    for p in POINTS:
        rows.append([p] + [SHORT[bundle["vargas"][str(n)]["placements"][p] - 1] for n in order])
    w = (178 - 20) / len(order)
    key = "  ·  ".join(f"{SHORT[i]} {RASHIS[i][0]}" for i in range(12))
    limits = [["Chart", "Lagna", "Changes if the birth were earlier by", "or later by"]]
    for n in order:
        m = lagna_margin(bundle, n)
        limits.append([f"D{n}  {VARGAS[n][0]}", RASHIS[bundle["vargas"][str(n)]["placements"]["Lagna"] - 1][0], _span(m["earlier_min"]), _span(m["later_min"])])
    return [Paragraph(_upper("Every chart at a glance"), LABEL), _table(rows, [20 * mm] + [w * mm] * len(order), size=7.8, pad=2.4),
            Paragraph(key, SMALL),
            KeepTogether([Paragraph(_upper("How firmly each Lagna rests on the birth time"), LABEL), _table(limits, [50 * mm, 34 * mm, 54 * mm, 40 * mm], size=8.2, pad=2.4),
                          Paragraph("The arc from the Lagna to each boundary is exact. The clock figures convert that arc at the average of one degree every 4 minutes. "
                                    "The true rate varies with the sign rising and the latitude, so read them as a guide to scale. "
                                    "The Hora Lagna is steady for longer because it changes only twice in every two signs.", SMALL)])]


def _method(bundle: dict, now: datetime) -> list:
    from .taxonomy import versions
    rec, V = bundle["record"], versions()
    return [Paragraph(
        f"Sidereal zodiac, {rec['config']['ayanamsha'].capitalize()} ayanamsha {rec['ayanamsha_dms']}, {rec['config']['node_type']} node, whole sign houses, "
        f"Swiss Ephemeris {rec['ephemeris']['library_version']}. Divisional charts follow the commonly taught Parashari assignments. "
        f"Fingerprint {rec['fingerprint'][:16]}. Prepared {now.strftime('%B')} {now.day}, {now.year}. Dasha dates are in UTC. "
        f"Versions. Engine {V['engine']}, life areas {V['taxonomy']}, interpretation rules {V['interpretation_rules']}, PDF template {V['pdf_template']}.", SMALL),
        Paragraph("Jyotisha is a traditional interpretive practice. The readings apply commonly taught Parashari principles by fixed rules and have not been reviewed by a practicing astrologer. "
                  "They describe tendencies and periods of emphasis, never a guaranteed event, and are not medical, financial or legal advice.", SMALL)]


def _plain_identity(bundle: dict) -> list:
    """Three sentences a newcomer can read before any table."""
    g = {x["term"]: x for x in guide.glossary(bundle)}
    return [Paragraph(_upper("In simple words"), LABEL)] + [
        Paragraph(f"<b>{t}.</b> {g[t]['plain']} {g[t]['in_your_chart']}", TIGHT) for t in ("Lagna", "Rashi", "Nakshatra", "Mahadasha")]


def _glossary_section(bundle: dict) -> list:
    rows = [["Word", "What it means", "In your chart"]]
    for x in guide.glossary(bundle):
        rows.append([Paragraph(f"<b>{x['term']}</b>", CELL), Paragraph(x["plain"], CELL), Paragraph(x["in_your_chart"], CELL)])
    return [Paragraph("Every Jyotisha word in this report is explained here in everyday language, with the place it applies in your own chart.", BODY), Spacer(1, 4),
            _table(rows, [36 * mm, 70 * mm, 72 * mm], size=8, pad=2.6)]


def _yoga_section(bundle: dict, now: datetime) -> list:
    """Each established yoga explained for this chart, from the same interpretation the website shows. The rule and its conditions follow in smaller type."""
    y = interpret.build(bundle, now)["yogas"]
    out = [Paragraph("A yoga is a named combination of planets. The same yoga reads differently from one chart to the next, because it depends on which houses the planets rule "
                     "for your rising sign, where they sit and how strong they are. Each one below is explained for your chart.", BODY),
           KeepTogether([Paragraph(_upper("How they stand together"), LABEL)] + [Paragraph(t, BODY) for t in y["synthesis"]])]
    for e in y["established"]:
        out.append(KeepTogether([Paragraph(_upper(f"{e['name']}  ·  {e['status']}"), LABEL), Paragraph(" ".join(e["in_life"][:2]), BODY)]))
        if e["in_life"][2:]:
            out.append(Paragraph(" ".join(e["in_life"][2:]), BODY))
        for head, k in YOGA_PARTS[1:]:
            if e[k]:
                out.append(Paragraph(f"<b>{head}.</b> " + " ".join(e[k]), BODY))
        out += [Paragraph(f"<b>In your chart, overall.</b> {e['conclusion']}", BODY), Spacer(1, 5)]
    rows = [["Checked", "Status", "What decides it"]]
    for x in y["partial"]:
        rows.append([Paragraph(x["name"], CELL), Paragraph("Partly formed", CELL), Paragraph(x["text"], CELL)])
    for x in y["not_evaluated"]:
        rows.append([Paragraph(x["name"], CELL), Paragraph("Not evaluated", CELL), Paragraph(x["text"], CELL)])
    if len(rows) > 1:
        out += [Spacer(1, 6), _table(rows, [50 * mm, 30 * mm, 98 * mm], size=8, pad=2.6)]
    if y["not_established"]:
        out.append(Paragraph("Checked and not formed in your chart. " + ", ".join(y["not_established"]) + ".", SMALL))
    out.append(Paragraph(y["note"], SMALL))
    return out


AREA = ParagraphStyle("area", parent=BODY, fontSize=9.2, leading=12.5, spaceAfter=3.2)


def _sections(sections: list) -> list:
    out = []
    for x in sections:
        if x["points"]:
            out.append(KeepTogether([Paragraph(_upper(x["heading"]), LABEL)] + [Paragraph(t, BODY) for t in x["points"][:1]]))
            out += [Paragraph(t, BODY) for t in x["points"][1:]]
    return out


def _yoga_evidence(bundle: dict, now: datetime) -> list:
    """How each established yoga forms in this chart. The traditional meaning, the placements, the rule and every condition."""
    out = []
    for e in interpret.build(bundle, now)["yogas"]["established"]:
        r = e["reasoning"]
        why = [f"<b>Traditional meaning.</b> {e['traditional']}", "<b>Why it forms in your chart.</b> " + " ".join(e["in_chart"]), f"<b>Rule.</b> {r['rule']}"] + r["conditions"]
        if r["roles"]:
            why.append("<b>Role for this Lagna.</b> " + ". ".join(r["roles"]) + ".")
        if r["disputed"]:
            why.append(f"<b>Where authorities differ.</b> {r['disputed']}")
        out += [Paragraph(_upper(e["name"]), LABEL), _bullets(why), Spacer(1, 4)]
    return out


def _glance(bundle: dict, now: datetime, brief: bool = False) -> list:
    """Understanding your horoscope. The person's nature, strengths, what takes effort, what is distinctive and the chapter of life they are in."""
    return _sections(interpret.build(bundle, now)["overview"]["sections"])


def _areas_personal(bundle: dict, now: datetime) -> list:
    """Each life area in two or three sentences about the person. An assessment, one observation and how it may show."""
    full = interpret.build(bundle, now)
    out = []
    for a in full["areas"].values():
        text = " ".join([a["assessment"]] + a["interpretation"][1:2] + a["everyday"][:1])
        out.append(Paragraph(f"<b>{a['label']}.</b> {text}", AREA))
    return out


def _timeline(bundle: dict, now: datetime) -> list:
    """The major period you are in as one bar, divided into its sub periods, with today marked."""
    t = interpret.build(bundle, now)["periods"]["timeline"]
    if not t or not t["parts"]:
        return []
    w, h, top = 178 * mm, 46, 30
    d = Drawing(w, h)
    t0, t1 = datetime.fromisoformat(t["start"]), datetime.fromisoformat(t["end"])
    span = (t1 - t0).total_seconds()
    x = 0.0
    for part in t["parts"]:
        a, b = datetime.fromisoformat(part["start"]), datetime.fromisoformat(part["end"])
        pw = (b - a).total_seconds() / span * w
        d.add(Rect(x, top - 12, pw, 12, fillColor=JADE if part["current"] else TINT, strokeColor=colors.white, strokeWidth=0.8))
        if pw > 22:
            d.add(String(x + pw / 2, top - 9, part["lord"], fontName=SERIF_BOLD if part["current"] else SERIF, fontSize=6.4, fillColor=colors.white if part["current"] else INDIGO, textAnchor="middle"))
            d.add(String(x + 1.5, top - 21, str(a.year), fontName=SERIF, fontSize=6, fillColor=SLATE))
        x += pw
    nx = (now - t0).total_seconds() / span * w
    d.add(Line(nx, top - 15, nx, top + 4, strokeColor=GOLD, strokeWidth=1.2))
    d.add(String(min(max(nx, 10), w - 10), top + 6, "Today", fontName=SERIF_BOLD, fontSize=6.4, fillColor=INDIGO, textAnchor="middle"))
    d.add(String(w, top - 21, str(t1.year), fontName=SERIF, fontSize=6, fillColor=SLATE, textAnchor="end"))
    nxt = f" The {t['next']} period follows." if t["next"] else ""
    return [Paragraph(_upper(f"Your {t['lord']} major period, {t0.year} to {t1.year}"), LABEL), d,
            Paragraph(f"Each block is one sub period, named by its planet. The darker block is the one you are in.{nxt}", SMALL)]


def _lord_line(c: dict, lord: str) -> str:
    """Where a period lord sits and what it rules, in one sentence, from the chart."""
    e = c["planets"][lord]
    rules = f", and rules the {' and '.join(_ordinal(h) for h in e['owns_houses'])} house{'s' if len(e['owns_houses']) > 1 else ''}" if e.get("owns_houses") else ""
    dig = "" if e["dignity"]["status"] == "not assigned" else f", {_a(e['dignity']['status'])}"
    return f"{lord} sits in {e['sign']}{dig}, in the {_ordinal(e['house'])} house of {R.HOUSE_PLAIN[e['house']]}{rules}."


def _current_periods(bundle: dict, now: datetime) -> list:
    """Your Current Planetary Periods. The three running levels with exact dates, a chart specific reading and what comes next.

    Every date is read from bundle["dasha"] and bundle["running"], the same data the website and the other reports use.
    """
    from .insight import period_profile
    run, dasha, c = bundle["running"], bundle["dasha"], bundle["analysis"]
    if not run:
        return []
    birth_day = R.day(bundle["record"]["input"]["birth_date"])

    def span(per):
        return f"{birth_day if per['start'] < dasha['birth'] else R.day(per['start'])} to {R.day(per['end'])}"
    md, ad, pd = run["mahadasha"], run["antardasha"], run.get("pratyantardasha")
    def cell(label, per, size):
        if not per:
            return ""
        return [Paragraph(label, ParagraphStyle("pl", parent=LABEL, spaceBefore=0, spaceAfter=2, fontSize=7.2, leading=9)),
                Paragraph(per["lord"], ParagraphStyle("pn", fontName=SERIF_BOLD, fontSize=size, leading=size * 1.2, textColor=INDIGO, spaceAfter=2)),
                Paragraph(span(per), ParagraphStyle("pd", parent=BODY, fontSize=8.8, leading=11.5)),
                Paragraph(f"{_remaining(per['end'], now)} remaining", SMALL)]
    head = Table([[cell("MAHADASHA · MAJOR PERIOD", md, 21), cell("ANTARDASHA · SUB PERIOD", ad, 14), cell("PRATYANTARDASHA · SUB SUB PERIOD", pd, 14)]],
                 colWidths=[62 * mm, 56 * mm, 60 * mm])
    head.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), TINT), ("BOX", (0, 0), (0, 0), 1.1, JADE), ("BOX", (1, 0), (-1, 0), 0.6, LINE), ("LINEAFTER", (1, 0), (1, 0), 0.6, LINE),
                              ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    out = [head, Paragraph(f"As of {now.strftime('%B')} {now.day}, {now.year}, the date this report was generated. Dates are in UTC, with a year of 365.25 days.", SMALL)]
    prof = period_profile(bundle, md["lord"], ad["lord"], now=now)
    blocks = {b["heading"].split(",")[0] if "," in b["heading"] else b["heading"]: b["points"] for b in prof["blocks"]}
    reading = [f"<b>{md['lord']}, the Mahadasha lord.</b> {md['lord']} stands for {R.STANDS_FOR[md['lord']]}. " + " ".join(prof["blocks"][0]["points"][:3])]
    if ad["lord"] != md["lord"] and len(prof["blocks"]) > 1:
        reading.append(f"<b>{ad['lord']}, the Antardasha lord, shapes the focus within it.</b> " + " ".join(prof["blocks"][1]["points"][:3]))
        if len(prof["blocks"]) > 2:
            reading.append("<b>How the two relate.</b> " + " ".join(prof["blocks"][2]["points"][:2]))
    else:
        reading.append(f"<b>The Antardasha is also {md['lord']}'s.</b> The same houses and relationships are doubled for this stretch, so the Mahadasha lord's own placement is read on its own terms.")
    if pd:
        reading.append(f"<b>{pd['lord']}, the Pratyantardasha lord, colours the immediate weeks and months.</b> {_lord_line(c, pd['lord'])}")
    themes = []
    for lord in dict.fromkeys([md["lord"], ad["lord"]]):
        e = c["planets"][lord]
        hs = set(e.get("owns_houses") or []) | {e["house"]}
        for key, a in AREAS.items():
            if hs & set(a["houses"]) and len(themes) < 3 and not any(t.startswith(a["label"]) for t in themes):
                why = f"{lord} rules the {_ordinal(next(h for h in a['houses'] if h in hs))} house" if set(a["houses"]) & set(e.get("owns_houses") or []) else f"{lord} sits in the {_ordinal(e['house'])} house"
                themes.append(f"{a['label']}, because {why}")
    if themes:
        reading.append("<b>Life themes given emphasis.</b> " + ". ".join(themes) + ".")
    out += [Paragraph(_upper("What is read from these periods in your chart"), LABEL)] + [Paragraph(t, TIGHT) for t in reading]
    out.append(Paragraph("These lines state traditional readings of where the period lords sit in your chart. They describe emphasis. They do not say what will happen.", SMALL))

    cur = next(m for m in dasha["mahadashas"] if m["start"] == md["start"])
    nxt_ad = next((a for a in cur["antardashas"] if a["start"] == ad["end"]), None)
    rows = [["Coming next", "From", "To", "In your chart"]]
    if nxt_ad:
        rows.append([Paragraph(f"<b>{nxt_ad['lord']}</b> Antardasha", CELL), R.day(nxt_ad["start"]), R.day(nxt_ad["end"]), Paragraph(_lord_line(c, nxt_ad["lord"]), CELL)])
    later = [m for m in dasha["mahadashas"] if m["start"] >= md["end"]][:3]
    for m in later:
        rows.append([Paragraph(f"<b>{m['lord']}</b> Mahadasha", CELL), R.day(m["start"]), R.day(m["end"]), Paragraph(_lord_line(c, m["lord"]), CELL)])
    if len(rows) > 1:
        out += [Paragraph(_upper("Upcoming periods"), LABEL), _table(rows, [36 * mm, 30 * mm, 30 * mm, 82 * mm], size=8, pad=2.6)]
    return out


class _Doc(SimpleDocTemplate):
    """Feeds headings to the table of contents and the PDF outline, and draws the running header and footer."""

    def __init__(self, buf, header_left: str, header_right: str, **kw):
        super().__init__(buf, **kw)
        self.header_left, self.header_right, self._n = header_left, header_right, 0

    def beforeDocument(self):
        self._n = 0            # each layout pass must number its headings the same way

    def afterFlowable(self, flowable):
        toc = getattr(flowable, "toc", None)
        if toc:
            self._n += 1
            key = f"s{self._n}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(toc[1], key, level=toc[0], closed=False)
            self.notify("TOCEntry", (toc[0], toc[1], self.page, key))

    def decorate(self, canvas, _doc):
        canvas.saveState()
        canvas.setFillColor(SLATE)
        canvas.setFont(SERIF, 7.5)
        canvas.drawString(16 * mm, 9 * mm, "My Janma Patrika  ·  Developed by Supriya Rajeev")
        canvas.drawRightString(A4[0] - 16 * mm, 9 * mm, f"Page {canvas.getPageNumber()}")
        if canvas.getPageNumber() > 1:
            canvas.drawString(16 * mm, A4[1] - 11 * mm, self.header_left)
            canvas.drawRightString(A4[0] - 16 * mm, A4[1] - 11 * mm, self.header_right)
            canvas.setStrokeColor(LINE)
            canvas.setLineWidth(0.5)
            canvas.line(16 * mm, A4[1] - 13 * mm, A4[0] - 16 * mm, A4[1] - 13 * mm)
        canvas.restoreState()


def _pair(bundle: dict, size: float = 230) -> list:
    charts = Table([[_chart(bundle, "1", "Rāśi", size), _chart(bundle, "9", "Navamsa", size)]], colWidths=[89 * mm, 89 * mm])
    charts.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return [charts, Paragraph("The tinted box with the corner mark is the Lagna. The small number in each box is its house. Signs stay fixed, with Meena at the top left and the rest "
                              "running clockwise. (R) marks a retrograde planet. The Navamsa is a division of the birth chart and is never read in its place.", SMALL)]


def build_pdf(bundle: dict, now: datetime, kind: str = "comprehensive", varga: int | None = None) -> bytes:
    """The report as PDF bytes. kind is essential or comprehensive. varga, when given, returns that one chart alone."""
    if kind not in KINDS:
        raise ValueError(f"Unknown report kind {kind}")
    if varga is not None and varga not in VARGAS:
        raise ValueError(f"Unsupported varga D{varga}")
    rec = bundle["record"]
    order = sorted(VARGAS)

    if varga is not None:
        label = f"D{varga} {VARGAS[varga][0]}"
        story = [Paragraph(_upper("My Janma Patrika"), KICKER), Paragraph(f"{VARGAS[varga][0]} chart", H1), Paragraph(_birth_line(rec), SUB)]
        story += _varga_section(bundle, varga, level=0, size=212)
        story += [Paragraph(_upper("Birth identity"), LABEL), _identity(bundle, compact=True), Spacer(1, 10)] + _method(bundle, now)
    elif kind == "essential":
        label = KINDS[kind]
        story = [Paragraph(_upper(label), KICKER), Paragraph("My Janma Patrika", H1),
                 Paragraph("Your Vedic birth chart. Parashari Jyotisha, sidereal zodiac, Lahiri ayanamsha.", SUB),
                 _heading("Birth identity"), _identity(bundle)] + _plain_identity(bundle) + [Spacer(1, 4), _heading("Rāśi and Navamsa charts")] + _pair(bundle, 176) + [Spacer(1, 6)] + _method(bundle, now)
        full = interpret.build(bundle, now)
        story += [PageBreak(), _heading(full["overview"]["title"])] + _glance(bundle, now)
        story += [PageBreak(), _heading("Your life areas")] + _areas_personal(bundle, now)
        story += [PageBreak(), _heading(full["periods"]["title"])] + _sections(full["periods"]["sections"]) + [Spacer(1, 6)] + _timeline(bundle, now)
        story += [Spacer(1, 8), Paragraph(GENERAL_NOTE, SMALL), Paragraph("The full table of planetary positions, every divisional chart and the complete list of period dates are in the Comprehensive Janma Patrika "
                                          "and on the Birth Chart, Planets and Dasha pages of the website.", SMALL)]
    else:
        label = KINDS[kind]
        toc = TableOfContents()
        toc.levelStyles = [TOC1, TOC2]
        toc.dotsMinLevel = 0
        story = [Paragraph(_upper(label), KICKER), Paragraph("My Janma Patrika", H1),
                 Paragraph("Your Vedic birth chart in full. Parashari Jyotisha, sidereal zodiac, Lahiri ayanamsha.", SUB),
                 _heading("Birth identity"), _identity(bundle), Spacer(1, 8), Paragraph("Contents", H2), toc,
                 PageBreak(), _heading("Understanding your horoscope")] + _glance(bundle, now) + [PageBreak(), _heading("Rāśi and Navamsa charts")] + _pair(bundle)
        story += [Spacer(1, 4), _heading("Planetary positions")] + _positions(bundle)
        per = interpret.build(bundle, now)["periods"]
        story += [PageBreak(), _heading(per["title"])] + _sections(per["sections"]) + [Spacer(1, 6)] + _timeline(bundle, now)
        story += [PageBreak(), _heading("Your Current Planetary Periods")] + _current_periods(bundle, now)
        story += [PageBreak(), _heading("Vimshottari Dasha, the full sequence")] + _dasha(bundle)
        story += [PageBreak(), _heading("Divisional charts"),
                  Paragraph(f"A divisional chart, or Varga, divides every sign into equal or ruled parts and maps each part to a sign. It gives a closer view of one area of life. "
                            f"This report includes the {len(order)} charts the calculation engine implements. They are a selected subset of the classical sixteen. D27, D40 and D45 are not included. "
                            "Each is produced by its own explicit rule, tested against hand worked cases and compared with the open source PyJHora library. "
                            "Other schools calculate some divisions differently. A divisional chart refines the birth chart. It never replaces it.", BODY)]
        story += _varga_summary(bundle) + [PageBreak()]
        for n in order:
            story += _varga_section(bundle, n) + [CondPageBreak(95 * mm)]
        story += [Paragraph("D27, D40 and D45 are not implemented in the engine, so they are not shown. No chart is included here without a tested rule.", SMALL), PageBreak()]
        story += [_heading("Sixteen areas of life"),
                  Paragraph("In Jyotisha each area of life is read from particular houses, the twelve divisions of the chart counted from your rising sign. "
                            "Each area below says what your chart suggests for you, and what to take from it. The chart evidence behind each reading is in the technical appendix at the end. "
                            "A label such as Mixed indications sums up how the main factors stand together. It is not a score.", BODY),
                  Paragraph(GENERAL_NOTE, SMALL), Spacer(1, 4)]
        set_out: dict = {}
        appendix: list = []
        full_areas = interpret.build(bundle, now)["areas"]
        for key in AREAS:
            m = full_areas[key]
            story.append(KeepTogether([Paragraph(_upper(f"{m['label']}  ·  {m['rating']}"), LABEL), Paragraph(f"<i>{m['represents']}</i>", TIGHT),
                                       Paragraph(m["interpretation"][0], BODY)]))
            for para in m["interpretation"][1:]:
                story.append(Paragraph(para, BODY))
            for head, k in AREA_PARTS[1:]:
                if m[k]:
                    story.append(Paragraph(f"<b>{head}.</b> " + " ".join(m[k]), BODY))
            story.append(Paragraph(f"<b>Overall assessment.</b> {m['takeaway']}", BODY))
            why = []
            for part in m["reasoning"]:
                if part["heading"] == "Traditional rules and sources":
                    pts = [x for x in part["points"] if x not in PRINCIPLES and not x.startswith("These are commonly taught")]     # the shared principles are printed once, after the areas
                elif part["heading"] == "Dasha timing":
                    pts = [x for x in part["points"] if not x.startswith("The running period is")]                               # the running period is given once, in the timing section
                elif part["heading"] in ("Houses and their lords", "Planetary placements and conditions"):
                    pts = []
                    for x in part["points"]:
                        if x in set_out:
                            pts.append(x.split(" is at ")[0].split(" at ")[0].split(". Its lord")[0] + f". Details are under {set_out[x]}.")
                        else:
                            set_out[x] = m["label"]
                            pts.append(x)
                else:
                    pts = part["points"]
                if pts:
                    why.append(f"<b>{part['heading']}.</b> " + " ".join(pts).replace("Of these, ", "Of the running period lords, "))
            pb = m["principles_behind"]
            why.append("<b>Traditional principles behind this reading.</b> " + "; ".join(p["title"] for p in pb["principles"]) + ". " + pb["derivation"]
                       + (" Sources. " + "; ".join(pb["sources"]) + "." if pb["sources"] else ""))
            if why:
                appendix += [Paragraph(_upper(m["label"]), LABEL), Paragraph("The traditional reasoning", TIGHT), _bullets(why), Spacer(1, 4)]
            story.append(Spacer(1, 6))
        appendix.append(KeepTogether([Paragraph(_upper("The principles named above, in full"), LABEL), _bullets(list(PRINCIPLES) + [
            "These are commonly taught Parashari principles. Each area above names only the principles its own reading used. How they are applied is set out under Method and limits."])]))
        timing = _timing_answer(bundle, now)
        story.append(KeepTogether([Paragraph(_upper(timing["title"]), LABEL)] + [Paragraph(t, BODY) for t in interpret.build(bundle, now)["periods"]["summary"]]
                                  + [Paragraph("The section on your current and upcoming life periods, earlier in this report, reads this in full.", SMALL)]))
        story += [PageBreak(), _heading("Yogas in your chart")] + _yoga_section(bundle, now)
        story += [Spacer(1, 10), _heading("Method and limits")] + _method(bundle, now)
        story += [PageBreak(), _heading("Technical appendix"),
                  Paragraph("The readings in this report stand on their own. This appendix sets out the chart evidence behind them, for readers who know Jyotisha or wish to check the reasoning.", BODY),
                  Paragraph("Evidence for each area of life", H3)] + appendix + [Paragraph("Evidence for each yoga", H3)] + _yoga_evidence(bundle, now)
        story += [PageBreak(), _heading("Words used in this report")] + _glossary_section(bundle)

    buf = BytesIO()
    doc = _Doc(buf, f"My Janma Patrika  ·  {label}", _birth_line(rec), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
               topMargin=17 * mm, bottomMargin=16 * mm, title=f"My Janma Patrika. {label}", author="My Janma Patrika", subject="Vedic birth chart report")
    doc.multiBuild(story, onFirstPage=doc.decorate, onLaterPages=doc.decorate)
    return buf.getvalue()


# ---------------------------------------------------------------------------------------------------------------
# Janma Rashi Kundali. One landscape page, the primary download. A traditional reference sheet in royal blue and
# white with the D1 chart as its main element. Every value is read from the same bundle the application shows.
# ---------------------------------------------------------------------------------------------------------------

PAPERS = {"letter": (792.0, 612.0), "a4": (841.89, 595.28)}
ROYAL, ROYAL_SOFT, INK = colors.HexColor("#1B3A8C"), colors.HexColor("#C9DAF6"), colors.HexColor("#14213D")
ROW_BLUE, ROW_PINK, ROW_GREEN = colors.HexColor("#EAF1FC"), colors.HexColor("#FCEBF0"), colors.HexColor("#E9F6EC")
NOW_BLUE, NOW_PINK, NOW_GREEN = colors.HexColor("#C9DAF6"), colors.HexColor("#F6C9D6"), colors.HexColor("#C4E8CC")
LAGNA_FILL, MUTED = colors.HexColor("#FFF1D6"), colors.HexColor("#5B6577")
GRAHA_COLOUR = {"Lagna": "#0B6B6B", "Sun": "#B4411E", "Moon": "#3F5578", "Mars": "#B3262E", "Mercury": "#1E7A46", "Jupiter": "#9A6400",
                "Venus": "#9C3587", "Saturn": "#1B3A8C", "Rahu": "#444B57", "Ketu": "#7A4B2A"}
DASHA_YEARS = {"Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7, "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17}


def _ymd(months: float) -> str:
    """A span given in months of 30 days, the way Vimshottari sub periods are traditionally stated."""
    whole = int(months + 1e-9)
    days = round((months - whole) * 30)
    if days == 30:
        whole, days = whole + 1, 0
    y, m = divmod(whole, 12)
    return " ".join(x for x in (f"{y}y" if y else "", f"{m}m" if m else "", f"{days}d" if days else "") if x) or "0d"


def _remaining(end_iso: str, now: datetime) -> str:
    days = max((datetime.fromisoformat(end_iso) - now).total_seconds() / 86400, 0)
    return _ymd(days / 30.4375)


def _short_deg(dms: str) -> str:
    return dms.split("'")[0] + "′"


def build_kundali(bundle: dict, now: datetime, paper: str = "letter") -> bytes:
    """The one page Janma Rashi Kundali, landscape, on US Letter or A4."""
    from reportlab.pdfgen import canvas as _canvas

    if paper not in PAPERS:
        raise ValueError(f"Unknown paper size {paper}")
    W, H = PAPERS[paper]
    rec, run, dasha = bundle["record"], bundle["running"], bundle["dasha"]
    ident, rt, lg, moon = rec["birth_identity"], rec["resolved_time"], rec["lagna"], rec["grahas"]["Moon"]
    place = bundle["vargas"]["1"]["placements"]
    buf = BytesIO()
    c = _canvas.Canvas(buf, pagesize=(W, H))
    c.setTitle("Janma Rashi Kundali. My Janma Patrika")
    c.setAuthor("My Janma Patrika")
    c.setSubject("D1 Rāśi chart, planetary positions and Vimshottari Dasha")

    def text(x, y, s, size=8, font=SERIF, fill=INK, align="l"):
        c.setFont(font, size)
        c.setFillColor(fill)
        (c.drawString if align == "l" else c.drawRightString if align == "r" else c.drawCentredString)(x, y, s)

    def fit(s, size, font, width):
        while size > 5 and pdfmetrics.stringWidth(s, font, size) > width:
            size -= 0.25
        return size

    M = 22
    c.setStrokeColor(ROYAL)
    c.setLineWidth(2.2)
    c.rect(M - 8, M - 8, W - 2 * M + 16, H - 2 * M + 16)
    c.setLineWidth(0.6)
    c.rect(M - 4.5, M - 4.5, W - 2 * M + 9, H - 2 * M + 9)

    # Header band and the line of birth details beneath it.
    band = 40
    top = H - M
    c.setFillColor(ROYAL)
    c.rect(M, top - band, W - 2 * M, band, stroke=0, fill=1)
    text(W / 2, top - 19, "JANMA RASHI KUNDALI", 17, SERIF_BOLD, colors.white, "c")
    text(W / 2, top - 33, "D1  ·  Rāśi Chart  ·  Sidereal Vedic Astrology", 9.5, SERIF, colors.white, "c")
    place_name = rec["input"].get("place_name") or f"{rec['input']['latitude']:.4f}, {rec['input']['longitude']:.4f}"
    detail = (f"Date of birth  {R.day(rec['input']['birth_date'])}     Time  {_clock(rec)} ({rt['zone_abbreviation']}, UTC{rt['utc_offset']})     "
              f"Place  {place_name}     Ayanamsha  Lahiri (Chitrapaksha) {_short_deg(rec['ayanamsha_dms'])}")
    c.setFillColor(ROW_BLUE)
    c.rect(M, top - band - 17, W - 2 * M, 17, stroke=0, fill=1)
    text(W / 2, top - band - 12, detail, fit(detail, 8.8, SERIF_BOLD, W - 2 * M - 16), SERIF_BOLD, ROYAL, "c")

    foot = 26
    y_top, y_bot = top - band - 17 - 8, M + foot + 4
    gap = 10
    left_w = (W - 2 * M - gap) * 0.55
    right_x, right_w = M + left_w + gap, (W - 2 * M - gap) * 0.45

    def bar(x, y, w, label, h=14):
        c.setFillColor(ROYAL)
        c.rect(x, y - h, w, h, stroke=0, fill=1)
        text(x + w / 2, y - h + 4, label, 8.6, SERIF_BOLD, colors.white, "c")
        return y - h

    def grid(x, y, w, title, head, rows, widths, tint, now_tint, current=None, row_h=11.6, coloured=False):
        """A titled table. Returns the y of its bottom edge."""
        y = bar(x, y, w, title)
        xs = [x]
        for f in widths:
            xs.append(xs[-1] + w * f)
        c.setFillColor(ROYAL_SOFT)
        c.rect(x, y - row_h, w, row_h, stroke=0, fill=1)
        for i, hd in enumerate(head):
            text(xs[i] + 4, y - row_h + 3.4, hd, 7.4, SERIF_BOLD, ROYAL)
        y -= row_h
        for r_i, row in enumerate(rows):
            is_now = current is not None and r_i == current
            c.setFillColor(now_tint if is_now else tint if r_i % 2 == 0 else colors.white)
            c.rect(x, y - row_h, w, row_h, stroke=0, fill=1)
            for i, cell in enumerate(row):
                font = SERIF_BOLD if (i == 0 or is_now) else SERIF
                fill = colors.HexColor(GRAHA_COLOUR.get(str(cell).split(" ")[0], "#14213D")) if (i == 0 and coloured) else INK
                s = str(cell)
                text(xs[i] + 4, y - row_h + 3.4, s, fit(s, 7.8, font, xs[i + 1] - xs[i] - 6), font, fill)
            y -= row_h
        c.setStrokeColor(ROYAL)
        c.setLineWidth(0.8)
        c.rect(x, y, w, (len(rows) + 1) * row_h + 14)
        return y

    # ---- right column. Positions, Mahadashas, Antardashas of the running Mahadasha.
    pos = [["Lagna", lg["rashi"], _short_deg(lg["degrees_in_rashi_dms"]), f"{lg['nakshatra']} ({lg['pada']})"]]
    for n, g in rec["grahas"].items():
        retro = " (R)" if g.get("retrograde") and n not in ("Rahu", "Ketu") else ""
        pos.append([n + retro, g["rashi"], _short_deg(g["degrees_in_rashi_dms"]), f"{g['nakshatra']} ({g['pada']})"])
    mds = [m for m in dasha["mahadashas"] if m["end"] > dasha["birth"]][:9]
    md_rows, md_now = [], None
    for i, m in enumerate(mds):
        first = m["start"] < dasha["birth"]
        bal = dasha["balance_at_birth"]["as_years_months_days"]
        dur = f"{bal[0]}y {bal[1]}m {bal[2]}d left" if first else f"{m['years']} years"
        md_rows.append([m["lord"], R.day(rec["input"]["birth_date"]) if first else R.day(m["start"]), R.day(m["end"]), dur])
        if run and run["mahadasha"]["start"] == m["start"]:
            md_now = i
    ad_rows, ad_now, cur = [], None, None
    if run:
        cur = next(m for m in dasha["mahadashas"] if m["start"] == run["mahadasha"]["start"])
        for i, a in enumerate(cur["antardashas"]):
            ad_rows.append([a["lord"], R.day(a["start"]), R.day(a["end"]), _ymd(DASHA_YEARS[cur["lord"]] * DASHA_YEARS[a["lord"]] / 10)])
            if a["start"] == run["antardasha"]["start"]:
                ad_now = i
    n_rows = len(pos) + len(md_rows) + len(ad_rows) + 3
    row_h = min(12.4, (y_top - y_bot - 3 * 14 - 2 * 7) / n_rows)
    y = grid(right_x, y_top, right_w, "PLANETARY POSITIONS", ["Graha", "Rāśi", "Degree", "Nakshatra (Pada)"], pos, [0.25, 0.22, 0.16, 0.37],
             ROW_BLUE, NOW_BLUE, row_h=row_h, coloured=True)
    y = grid(right_x, y - 7, right_w, "VIMSHOTTARI MAHADASHA", ["Mahadasha lord", "Start", "End", "Duration"], md_rows, [0.22, 0.29, 0.29, 0.20],
             ROW_PINK, NOW_PINK, md_now, row_h=row_h, coloured=True)
    if ad_rows:
        grid(right_x, y - 7, right_w, f"ANTARDASHA IN {cur['lord'].upper()} MAHADASHA", ["Antardasha", "Start", "End", "Duration"], ad_rows,
             [0.22, 0.29, 0.29, 0.20], ROW_GREEN, NOW_GREEN, ad_now, row_h=row_h, coloured=True)

    # ---- left column. Chart, legend, current period boxes, Moon and Lagna details.
    box_h, det_h = 44, 14 + 5 * 11.2
    size = min(y_top - y_bot - box_h - det_h - 16, left_w - 96)
    cx, cy, cell = M, y_top - size, size / 4
    by_sign: dict[int, list] = {}
    for name in POINTS:
        g = lg if name == "Lagna" else rec["grahas"][name]
        retro = "(R)" if g.get("retrograde") and name not in ("Rahu", "Ketu") else ""
        by_sign.setdefault(place[name], []).append((name, f"{ABBR[name]}{retro} {_short_deg(g['degrees_in_rashi_dms'])}"))
    for sign, (row, col) in CELLS.items():
        x, yy = cx + (col - 1) * cell, cy + size - row * cell
        is_lagna = place["Lagna"] == sign
        c.setFillColor(LAGNA_FILL if is_lagna else colors.white)
        c.setStrokeColor(ROYAL)
        c.setLineWidth(0.8)
        c.rect(x, yy, cell, cell, stroke=1, fill=1)
        if is_lagna:
            c.setFillColor(ROYAL)
            p = c.beginPath()
            p.moveTo(x, yy + cell); p.lineTo(x + 13, yy + cell); p.lineTo(x, yy + cell - 13); p.close()
            c.drawPath(p, stroke=0, fill=1)
        text(x + (15 if is_lagna else 4), yy + cell - 9.5, RASHIS[sign - 1][0].upper(), 6.4, SERIF_BOLD, ROYAL)
        text(x + cell - 4, yy + cell - 10, str((sign - place["Lagna"]) % 12 + 1), 7.5, SERIF_BOLD, MUTED, "r")
        tags = by_sign.get(sign, [])
        fs = min(9.4, (cell - 16) / (max(len(tags), 1) * 1.22))
        y0 = yy + (cell - 12) / 2 + (len(tags) - 1) * fs * 1.22 / 2 - fs * 0.3
        for i, (name, label) in enumerate(tags):
            text(x + cell / 2, y0 - i * fs * 1.22, label, fs, SERIF_BOLD, colors.HexColor(GRAHA_COLOUR[name]), "c")
    c.setLineWidth(1.8)
    c.setStrokeColor(ROYAL)
    c.rect(cx, cy, size, size)
    mid_x, mid_y = cx + size / 2, cy + size / 2
    text(mid_x, mid_y + 40, "D1  ·  RĀŚI CHART", 7.4, SERIF_BOLD, ROYAL, "c")
    text(mid_x, mid_y + 22, "Janma Kundali", 15, SERIF_BOLD, ROYAL, "c")
    c.setStrokeColor(GOLD)
    c.setLineWidth(0.8)
    c.line(mid_x - 22, mid_y + 14, mid_x + 22, mid_y + 14)
    centre = [R.day(rec["input"]["birth_date"]), f"{_clock(rec)}  {rt['zone_abbreviation']}", place_name,
              f"Lagna {ident['lagna']} {_short_deg(ident['lagna_degrees'])}", f"Janma Rāśi {ident['janma_rashi']}",
              f"{ident['janma_nakshatra']}, Pada {ident['nakshatra_pada']}"]
    for i, line in enumerate(centre):
        bold = i >= 3
        text(mid_x, mid_y + 1 - i * 11.4, line, fit(line, 8.6, SERIF_BOLD if bold else SERIF, 2 * cell - 12), SERIF_BOLD if bold else SERIF, INK, "c")

    lx, lw = cx + size + 8, left_w - size - 8
    ly = bar(lx, y_top, lw, "LEGEND")
    names = {"Lagna": "Lagna", "Sun": "Sūrya", "Moon": "Chandra", "Mars": "Maṅgala", "Mercury": "Budha", "Jupiter": "Guru", "Venus": "Śukra",
             "Saturn": "Śani", "Rahu": "Rāhu", "Ketu": "Ketu"}
    step = min(13.5, (size - 14 - 46) / 10)
    for i, name in enumerate(POINTS):
        yy = ly - 11 - i * step
        text(lx + 4, yy, ABBR[name], 8, SERIF_BOLD, colors.HexColor(GRAHA_COLOUR[name]))
        text(lx + 20, yy, name if name == "Lagna" else f"{name}", 7.6, SERIF, INK)
        text(lx + lw - 3, yy, names[name] if name != "Lagna" else "", 6.8, SERIF, MUTED, "r")
    yy = ly - 11 - 10 * step - 3
    for i, line in enumerate(("(R) retrograde", "Shaded box is the Lagna", "Number is the house", "Signs run clockwise")):
        text(lx + 4, yy - i * 9.4, line, 6.6, SERIF, MUTED)
    c.setStrokeColor(ROYAL)
    c.setLineWidth(0.8)
    c.rect(lx, cy, lw, size)

    by = cy - 8
    half = (left_w - 8) / 2
    if run:
        for i, (label, key, tint) in enumerate((("CURRENT MAHADASHA", "mahadasha", NOW_PINK), ("CURRENT ANTARDASHA", "antardasha", NOW_GREEN))):
            x = M + i * (half + 8)
            yb = bar(x, by, half, label, 13)
            c.setFillColor(tint)
            c.rect(x, by - box_h, half, box_h - 13, stroke=0, fill=1)
            p = run[key]
            text(x + 6, yb - 13, p["lord"], 12, SERIF_BOLD, colors.HexColor(GRAHA_COLOUR[p["lord"]]))
            text(x + half - 6, yb - 12, f"{_remaining(p['end'], now)} remaining", 8, SERIF_BOLD, INK, "r")
            text(x + 6, yb - 25, f"{R.day(rec['input']['birth_date']) if p['start'] < dasha['birth'] else R.day(p['start'])}  to  {R.day(p['end'])}", 8, SERIF, INK)
            c.setStrokeColor(ROYAL)
            c.rect(x, by - box_h, half, box_h)
    dy = by - box_h - 8
    moon_rows = [["Rāśi", f"{moon['rashi']} ({moon['rashi_english']})"], ["Nakshatra", moon["nakshatra"]], ["Pada", str(moon["pada"])],
                 ["Degree", _short_deg(moon["degrees_in_rashi_dms"])], ["Nakshatra lord", moon["nakshatra_lord"]]]
    lagna_rows = [["Rāśi", f"{lg['rashi']} ({lg['rashi_english']})"], ["Degree", _short_deg(lg["degrees_in_rashi_dms"])], ["Nakshatra", lg["nakshatra"]],
                  ["Pada", str(lg["pada"])], ["Nakshatra lord", lg["nakshatra_lord"]]]
    for i, (title, rows, tint) in enumerate((("MOON DETAILS", moon_rows, ROW_BLUE), ("LAGNA DETAILS", lagna_rows, ROW_GREEN))):
        x = M + i * (half + 8)
        yb = bar(x, dy, half, title)
        rh = (dy - 14 - y_bot) / 5
        for r_i, (k, v) in enumerate(rows):
            c.setFillColor(tint if r_i % 2 == 0 else colors.white)
            c.rect(x, yb - (r_i + 1) * rh, half, rh, stroke=0, fill=1)
            text(x + 6, yb - (r_i + 1) * rh + rh / 2 - 2.6, k, 7.8, SERIF, MUTED)
            text(x + half * 0.42, yb - (r_i + 1) * rh + rh / 2 - 2.6, v, 8, SERIF_BOLD, INK)
        c.setStrokeColor(ROYAL)
        c.rect(x, y_bot, half, dy - y_bot)

    # Footer. Convention, date prepared, a short note and the credit.
    c.setStrokeColor(ROYAL)
    c.setLineWidth(0.6)
    c.line(M, M + foot, W - M, M + foot)
    conv = (f"Sidereal zodiac  ·  Lahiri (Chitrapaksha) ayanamsha {rec['ayanamsha_dms']}  ·  {rec['config']['node_type'].capitalize()} Rahu and Ketu  ·  Whole sign houses  ·  "
            f"Swiss Ephemeris {rec['ephemeris']['library_version']}  ·  Vimshottari year {dasha['year_days']} days  ·  Fingerprint {rec['fingerprint'][:16]}")
    text(M, M + foot - 10, conv, fit(conv, 7.2, SERIF, W - 2 * M), SERIF, INK)
    text(M, M + 5, f"Prepared {now.strftime('%B')} {now.day}, {now.year} (UTC).  A traditional Jyotisha reference sheet. Dasha dates are period boundaries, not dates of events.", 7, SERIF, MUTED)
    text(W - M, M + 5, "My Janma Patrika  ·  Developed by Supriya Rajeev", 7, SERIF, MUTED, "r")
    c.showPage()
    c.save()
    return buf.getvalue()
