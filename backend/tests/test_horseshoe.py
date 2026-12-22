from datetime import datetime, timezone
from pathlib import Path

import pytest

from collectors.adapters.horseshoe import parse
from collectors.snow_report import ResortStatus

FIXTURE = Path(__file__).parent / "fixtures" / "horseshoe.html"  # saved Dec 21, 2026 (closed)
NOW = datetime(2026, 12, 21, 22, 0, tzinfo=timezone.utc)


def load():
    return FIXTURE.read_text(encoding="utf-8")


def test_parse_closed_page():
    report = parse(load(), NOW)

    assert report.status == ResortStatus.CLOSED
    assert report.runs_open == 0
    assert report.runs_total == 25          # 8 easy + 15 difficult + 2 more difficult
    assert report.lifts_open == 0
    assert report.lifts_total == 6
    assert report.base_depth_cm is None     # the Base Depth field is empty
    assert report.new_snow_24h_cm == 0
    # "Updated: Monday, December 21, 2026" = midnight Toronto = 05:00 UTC
    assert report.reported_at == datetime(2026, 12, 21, 5, 0, tzinfo=timezone.utc)


def test_run_open_in_one_session_counts_once():
    # Open "Ponyback" (the first run) for both day and night: it's still one run
    html = load().replace('<td class="closed">', '<td class="open">', 2)
    report = parse(html, NOW)

    assert report.runs_open == 1
    assert report.status == ResortStatus.OPEN


def test_terrain_park_is_not_counted_as_a_run():
    report = parse(load(), NOW)
    assert report.runs_total == 25  # the page lists 27 rows, 2 of them terrain park


def test_unknown_status_class_raises():
    html = load().replace('<td class="closed">', '<td class="on-hold">', 1)
    with pytest.raises(ValueError, match="unknown status class"):
        parse(html, NOW)


def test_missing_sections_raise():
    with pytest.raises(ValueError, match="layout"):
        parse("<html><body>maintenance</body></html>", NOW)
