"""Measure how technical, generic and repetitive the Essential report reads. Invented births only. Prints one JSON object.

Run from the backend folder of any version of the code, so two versions can be compared.
    PYTHONPATH=. python tools/measure_reading.py
"""
import io
import json
import re
from datetime import date, datetime, time, timezone

import pypdf

from jyotisha.api import BirthInput, build_bundle
from jyotisha.report import build_pdf

NOW = datetime(2026, 12, 10, tzinfo=timezone.utc)
BIRTHS = [(date(1990, 1, 15), time(6, 30), 12.9716, 77.5946, "Asia/Kolkata"), (date(1975, 6, 15), time(12, 0), 13.0827, 80.2707, "Asia/Kolkata"),
          (date(1985, 3, 2), time(9, 15), 40.7128, -74.0060, "America/New_York"), (date(1996, 2, 29), time(23, 58), 51.5074, -0.1278, "Europe/London"),
          (date(2012, 6, 15), time(12, 0), 13.0827, 80.2707, "Asia/Kolkata")]
HOUSE = re.compile(r"\b\d{1,2}(?:st|nd|rd|th)(?: and \d{1,2}(?:st|nd|rd|th))? (?:house|houses|lord)\b")
PLANET = re.compile(r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn|Rahu|Ketu)\b")
SIGN = re.compile(r"\b(Mesha|Vrishabha|Mithuna|Karka|Simha|Kanya|Tula|Vrishchika|Dhanu|Makara|Kumbha|Meena)\b")
TERM = re.compile(r"\b(Nakshatra|Pada|Mahadasha|Antardasha|Pratyantardasha|Lagna|Navamsa|combust|retrograde|debilitated|exalted|dignity|aspect)\b", re.I)
GENERIC = ("can bring both", "ups and downs", "run in streaks", "both joy and", "wins and frustrations", "in equal measure", "good and bad", "come and go with circumstances", "uneven, with a few")


def main():
    rows, bodies = [], []
    for d, t, la, lo, tz in BIRTHS:
        b = build_bundle(BirthInput(d, t, la, lo, "Test place", tz, None), now=NOW)
        pages = [re.sub(r"\s+", " ", p.extract_text()) for p in pypdf.PdfReader(io.BytesIO(build_pdf(b, NOW, "essential"))).pages]
        body = " ".join(pages[1:])                                   # page 1 is the birth identity and the two charts in every version
        words = len(body.split())
        tech = len(HOUSE.findall(body)) + len(PLANET.findall(body)) + len(SIGN.findall(body)) + len(TERM.findall(body)) + body.count("°")
        sents = [s.strip() for s in re.split(r"(?<=[.?]) ", body) if len(s.split()) >= 6]
        rows.append({"pages": len(pages), "words_after_page_1": words, "house_references": len(HOUSE.findall(body)), "planet_names": len(PLANET.findall(body)), "sign_names": len(SIGN.findall(body)),
                     "degrees": body.count("°"), "technical_tokens_per_100_words": round(100 * tech / words, 1), "generic_phrases": sum(body.lower().count(g) for g in GENERIC),
                     "sentences_repeated_within_report_pct": round(100 * (len(sents) - len(set(sents))) / max(len(sents), 1), 1)})
        bodies.append(set(sents))
        comp = [re.sub(r"\s+", " ", p.extract_text()) for p in pypdf.PdfReader(io.BytesIO(build_pdf(b, NOW, "comprehensive"))).pages]
        ctext = " ".join(comp)
        try:
            areas = ctext[ctext.index("SELF, HEALTH & VITALITY"):ctext.index("LIFE PHASES, TURNING POINTS & TIMING")]
        except ValueError:
            areas = ""
        rows[-1].update({"comprehensive_pages": len(comp), "comprehensive_life_areas_words": len(areas.split()),
                         "comprehensive_life_areas_house_references": len(HOUSE.findall(areas)), "comprehensive_life_areas_planet_names": len(PLANET.findall(areas))})
    shared = [round(100 * len(bodies[i] & bodies[j]) / max(len(bodies[i]), 1), 1) for i in range(len(bodies)) for j in range(len(bodies)) if i < j]
    avg = {k: round(sum(r[k] for r in rows) / len(rows), 1) for k in rows[0]}
    print(json.dumps({"charts": len(rows), "average": avg, "sentences_shared_between_two_charts_pct_avg": round(sum(shared) / len(shared), 1), "per_chart": rows}))


if __name__ == "__main__":
    main()
