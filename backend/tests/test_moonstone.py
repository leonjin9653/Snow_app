from datetime import datetime, timezone
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from collectors.adapters.moonstone import parse
from collectors.snow_report import ResortStatus

FIXTURE = Path(__file__).parent / "fixtures" / "moonstone.html"
DEC_21 = FIXTURE.parent / "moonstone_2026-12-21.html"


def _without(selector):
    """The Dec 21 page with every element matching `selector` removed."""
    soup = BeautifulSoup(DEC_21.read_text(encoding="utf-8"), "html.parser")
    matches = soup.select(selector)
    assert matches, f"fixture has no {selector}; the test itself is stale"
    for element in matches:
        element.decompose()
    return str(soup)


@pytest.mark.parametrize("selector", [
    'a[href="#open-slopes"]',
    'a[href="#open-lifts"]',
    "div#base",
    "table.hours",
    "table.hours tr.active",
])
def test_missing_layout_element_raises(selector):
    with pytest.raises(ValueError, match="layout may have changed"):
        parse(_without(selector), datetime.now(timezone.utc))


def test_count_heading_without_numbers_raises():
    html = DEC_21.read_text(encoding="utf-8").replace("0/37", "--", 1)
    with pytest.raises(ValueError, match="open-slopes"):
        parse(html, datetime.now(timezone.utc))


def test_unrelated_page_raises():
    with pytest.raises(ValueError, match="layout may have changed"):
        parse("<html><body><h1>We're upgrading our site</h1></body></html>",
              datetime.now(timezone.utc))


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