"""Vimshottari Dasha. Sequence, balance, continuity and boundaries. Target is 100 percent."""
from datetime import datetime, timedelta, timezone
from fractions import Fraction

import pytest

from jyotisha.dasha import ORDER, running, upcoming, vimshottari
from jyotisha.zodiac import NAKSHATRA_SPAN, NAKSHATRAS

BIRTH = datetime(2000, 1, 1, 0, 0, tzinfo=timezone.utc)
LORDS = [n for n, _ in ORDER]
YEARS = dict(ORDER)


def P(s):
    return datetime.fromisoformat(s)


@pytest.mark.parametrize("k", range(27))
@pytest.mark.parametrize("where", [Fraction(0), Fraction(1, 1000), Fraction(1, 2), Fraction(999, 1000)])
def test_every_birth_nakshatra_start_middle_end(k, where):
    # Exact rational longitude. A float cannot represent every boundary exactly.
    lon = k * NAKSHATRA_SPAN + where * NAKSHATRA_SPAN
    d = vimshottari(lon, BIRTH)
    lord = NAKSHATRAS[k][1]
    assert d["starting_lord"] == lord == d["mahadashas"][0]["lord"]
    assert d["birth_nakshatra"] == NAKSHATRAS[k][0]
    assert d["balance_at_birth"]["years"] == pytest.approx(float((1 - where) * YEARS[lord]), abs=1e-6)
    start = LORDS.index(lord)
    assert [m["lord"] for m in d["mahadashas"]] == [LORDS[(start + i) % 9] for i in range(9)]
    first = d["mahadashas"][0]
    assert P(first["start"]) <= BIRTH < P(first["end"])
    total = (P(d["mahadashas"][-1]["end"]) - P(first["start"])).total_seconds() / 86400
    assert total == pytest.approx(120 * 365.25, abs=1e-4)


@pytest.mark.parametrize("lon", [0.0, 13.0, 77.7, 138.0229, 277.859, 359.999])
def test_no_gaps_no_overlaps_and_children_fill_parents(lon):
    d = vimshottari(lon, BIRTH)
    mds = d["mahadashas"]
    assert len(mds) == 9
    pds_total = 0
    for i, md in enumerate(mds):
        if i:
            assert md["start"] == mds[i - 1]["end"]
        ads = md["antardashas"]
        assert len(ads) == 9 and ads[0]["start"] == md["start"] and ads[-1]["end"] == md["end"]
        assert ads[0]["lord"] == md["lord"]
        mi = LORDS.index(md["lord"])
        assert [a["lord"] for a in ads] == [LORDS[(mi + j) % 9] for j in range(9)]
        md_days = (P(md["end"]) - P(md["start"])).total_seconds() / 86400
        for j, ad in enumerate(ads):
            if j:
                assert ad["start"] == ads[j - 1]["end"]
            ad_days = (P(ad["end"]) - P(ad["start"])).total_seconds() / 86400
            assert ad_days == pytest.approx(md_days * YEARS[ad["lord"]] / 120, abs=2e-5)
            pds = ad["pratyantardashas"]
            assert len(pds) == 9 and pds[0]["start"] == ad["start"] and pds[-1]["end"] == ad["end"]
            assert pds[0]["lord"] == ad["lord"]
            for m, pd in enumerate(pds):
                if m:
                    assert pd["start"] == pds[m - 1]["end"]
                assert P(pd["end"]) > P(pd["start"])
                pd_days = (P(pd["end"]) - P(pd["start"])).total_seconds() / 86400
                assert pd_days == pytest.approx(ad_days * YEARS[pd["lord"]] / 120, abs=3e-5)
            pds_total += len(pds)
    assert pds_total == 729


def test_worked_example_moon_at_zero_mesha():
    d = vimshottari(0.0, BIRTH)
    md = d["mahadashas"][0]
    assert md["lord"] == "Ketu" and md["start"] == "2000-01-01T00:00:00+00:00"
    assert P(md["end"]) == BIRTH + timedelta(days=7 * 365.25)
    assert d["balance_at_birth"]["as_years_months_days"] == [7, 0, 0]
    ad = md["antardashas"]
    assert ad[0]["lord"] == "Ketu" and P(ad[0]["end"]) == BIRTH + timedelta(days=7 * 7 / 120 * 365.25)
    assert ad[1]["lord"] == "Venus" and P(ad[1]["end"]) - P(ad[1]["start"]) == timedelta(days=7 * 20 / 120 * 365.25)
    assert d["mahadashas"][1]["lord"] == "Venus" and P(d["mahadashas"][1]["end"]) == BIRTH + timedelta(days=27 * 365.25)


def test_worked_example_half_way_through_rohini():
    lon = float(3 * NAKSHATRA_SPAN + NAKSHATRA_SPAN / 2)      # Rohini, lord Moon, 10 years
    d = vimshottari(lon, BIRTH)
    assert d["starting_lord"] == "Moon" and d["balance_at_birth"]["years"] == pytest.approx(5.0)
    assert P(d["mahadashas"][0]["start"]) == BIRTH - timedelta(days=5 * 365.25)
    assert P(d["mahadashas"][0]["end"]) == BIRTH + timedelta(days=5 * 365.25)


def test_year_length_convention_scales_every_period():
    a, b = vimshottari(100.0, BIRTH, 365.25), vimshottari(100.0, BIRTH, 360)
    la = (P(a["mahadashas"][3]["end"]) - P(a["mahadashas"][3]["start"])).total_seconds()
    lb = (P(b["mahadashas"][3]["end"]) - P(b["mahadashas"][3]["start"])).total_seconds()
    assert la / lb == pytest.approx(365.25 / 360, rel=1e-9)
    assert b["year_days"] == 360.0


def test_running_period_and_boundary_convention():
    d = vimshottari(138.0229, BIRTH)
    at_birth = running(d, BIRTH)
    assert at_birth["mahadasha"]["lord"] == d["starting_lord"]
    md2 = d["mahadashas"][1]
    edge = P(md2["start"])
    assert running(d, edge)["mahadasha"]["lord"] == md2["lord"]                       # start instant is included
    assert running(d, edge - timedelta(seconds=1))["mahadasha"]["lord"] == d["mahadashas"][0]["lord"]
    r = running(d, datetime(2026, 12, 8, tzinfo=timezone.utc))
    assert P(r["pratyantardasha"]["start"]) >= P(r["antardasha"]["start"]) >= P(r["mahadasha"]["start"])
    assert P(r["pratyantardasha"]["end"]) <= P(r["antardasha"]["end"]) <= P(r["mahadasha"]["end"])
    assert running(d, datetime(2300, 1, 1, tzinfo=timezone.utc)) is None


def test_upcoming_window_is_contiguous_and_starts_with_the_current_period():
    d = vimshottari(138.0229, BIRTH)
    now = datetime(2026, 12, 8, tzinfo=timezone.utc)
    rows = upcoming(d, now, 5.0)
    assert rows[0]["is_current"] and sum(r["is_current"] for r in rows) == 1
    for a, b in zip(rows, rows[1:]):
        assert a["end"] == b["start"]
    assert P(rows[-1]["end"]) >= now + timedelta(days=5 * 365.25)
    fine = upcoming(d, now, 1.0, level=3)
    assert all("pratyantardasha" in r for r in fine) and len(fine) > len(upcoming(d, now, 1.0))


def test_naive_datetime_rejected():
    with pytest.raises(ValueError):
        vimshottari(10.0, datetime(2000, 1, 1))
