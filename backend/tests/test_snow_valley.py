from datetime import datetime, timezone
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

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


def _with_skiing_status(text):
    """The fixture with the 'Skiing & Boarding' value replaced by `text`."""
    soup = BeautifulSoup(load(), "html.parser")
    for row in soup.select("tr.uael-table-row"):
        cells = row.find_all(["td", "th"])
        if len(cells) == 2 and "skiing" in cells[0].get_text().lower():
            cells[1].select_one(".uael-table__text-inner").string = text
    return str(soup)


@pytest.mark.parametrize("text, expected", [
    ("Closed", ResortStatus.CLOSED),
    ("Open", ResortStatus.OPEN),
    ("Open 9am - 9pm", ResortStatus.OPEN),
    ("Opening December 26", ResortStatus.UNKNOWN),
    ("Opening soon", ResortStatus.UNKNOWN),
    ("Reopens Saturday", ResortStatus.UNKNOWN),
    ("", ResortStatus.UNKNOWN),
])
def test_status_matches_whole_words(text, expected):
    assert parse(_with_skiing_status(text), NOW).status == expected


def test_decimal_new_snow_is_rounded_not_misread():
    cell = '<span class="uael-table__text-inner">{}</span>'
    html = load().replace(cell.format("0cm"), cell.format("2.5cm"), 1)  # new snow
    assert parse(html, NOW).new_snow_24h_cm == 3


@pytest.mark.parametrize("name", ["Runs", "Lifts"])
def test_missing_count_rows_raise(name):
    soup = BeautifulSoup(load(), "html.parser")
    for row in soup.select("div.lead-row"):
        if row.select_one(".lead-name").get_text(strip=True) == name:
            row.decompose()
    with pytest.raises(ValueError, match="layout"):
        parse(str(soup), NOW)