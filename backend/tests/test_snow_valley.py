from datetime import datetime, timezone
from pathlib import Path

import pytest

from collectors.adapters.snow_valley import parse
from collectors.snow_report import ResortStatus

FIXTURE = Path(__file__).parent / "fixtures" / "snow_valley_print.html"  # saved Dec 21, 2026 (closed)
NOW = datetime(2026, 12, 21, 22, 0, tzinfo=timezone.utc)


def load():
    return FIXTURE.read_text(encoding="utf-8")


def test_parse_closed_page():
    report = parse(load(), NOW)

    assert report.status == ResortStatus.CLOSED
    assert report.runs_open == 0
    assert report.runs_total == 21
    assert report.lifts_open == 0
    assert report.lifts_total == 8
    assert report.base_depth_cm == 0        # the page says "0cm"
    assert report.new_snow_24h_cm == 0
    # "December 11, 2026" = midnight Toronto = 05:00 UTC
    assert report.reported_at == datetime(2026, 12, 11, 5, 0, tzinfo=timezone.utc)


def test_open_day():
    cell = '<span class="uael-table__text-inner">{}</span>'
    html = (load()
            .replace("0/21 open", "14/21 open")
            .replace("0/8 open", "5/8 open")
            # New Snow is listed before Base Depth, so the first cell is new snow
            .replace(cell.format("0cm"), cell.format("5cm"), 1)
            .replace(cell.format("0cm"), cell.format("45cm"), 1))
    report = parse(html, NOW)

    assert report.status == ResortStatus.OPEN
    assert (report.runs_open, report.runs_total) == (14, 21)
    assert (report.lifts_open, report.lifts_total) == (5, 8)
    assert report.new_snow_24h_cm == 5
    assert report.base_depth_cm == 45


def test_missing_table_raises():
    with pytest.raises(ValueError, match="layout"):
        parse("<html><body>maintenance</body></html>", NOW)
