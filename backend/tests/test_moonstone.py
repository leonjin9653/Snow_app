from datetime import datetime, timezone
from pathlib import Path

from collectors.adapters.moonstone import parse
from collectors.snow_report import ResortStatus

FIXTURE = Path(__file__).parent / "fixtures" / "moonstone.html"


def test_parse_closed_page():
    html = FIXTURE.read_text(encoding="utf-8")
    report = parse(html, datetime.now(timezone.utc))

    assert report.status == ResortStatus.CLOSED
    assert report.runs_open == 0
    assert report.runs_total == 37
    assert report.lifts_open == 0
    assert report.lifts_total == 12
    assert report.base_depth_cm is None
    assert report.new_snow_24h_cm is None


def test_parse_december_page_with_zero_base():
    # Saved Dec 21, 2026: still closed, but now shows "Base Depth: 0"
    html = (FIXTURE.parent / "moonstone_2026-12-21.html").read_text(encoding="utf-8")
    report = parse(html, datetime.now(timezone.utc))

    assert report.status == ResortStatus.CLOSED
    assert report.base_depth_cm == 0
    assert (report.runs_open, report.runs_total) == (0, 37)
    assert (report.lifts_open, report.lifts_total) == (0, 12)


def test_open_slopes_means_open():
    html = (FIXTURE.parent / "moonstone_2026-12-21.html").read_text(encoding="utf-8")
    html = html.replace("0/37", "18/37", 1)
    report = parse(html, datetime.now(timezone.utc))

    assert report.status == ResortStatus.OPEN
    assert report.runs_open == 18