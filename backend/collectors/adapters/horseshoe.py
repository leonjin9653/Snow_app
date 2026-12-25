import re
from datetime import datetime

import httpx
from bs4 import BeautifulSoup

from collectors.numbers import first_amount
from collectors.snow_report import ResortStatus, SnowReport
from collectors.timeutil import toronto_date_to_utc

SLUG = "horseshoe"
REPORT_URL = "https://horseshoeresort.com/ski-report-trails/"
USER_AGENT = "SouthernOntarioSnowMap/0.1 (student project; lrjin@uwaterloo.ca)"

# Each run and lift row has one status cell per session (day 9:00-4:30, night 3:30-9:00).
# The site's stylesheet defines icons for "open" and "closed"; "not-available" means
# the run has no such session. Any other class is unknown, and parse() raises.
OPEN, CLOSED, NOT_AVAILABLE = "open", "closed", "not-available"
TERRAIN_PARK = "terrain park"  # counted separately from runs, as Moonstone does


def fetch() -> str:
    response = httpx.get(
        REPORT_URL,
        headers={"User-Agent": USER_AGENT},
        timeout=20,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.text


def parse(html: str, scraped_at: datetime) -> SnowReport:
    """Turn the page's HTML into a SnowReport. No internet needed, so it's testable."""
    soup = BeautifulSoup(html, "html.parser")
    alpine = soup.select_one("section.report-alpine")
    lifts = soup.select_one("section.report-lifts")
    if alpine is None or lifts is None:
        raise ValueError("alpine or lifts section not found; page layout may have changed")

    run_rows = [
        row
        for table in alpine.select("table.report-table")
        if _level(table) != TERRAIN_PARK
        for row in _status_rows(table)
    ]
    lift_rows = [row for table in lifts.select("table.report-table")
                 for row in _status_rows(table)]
    # Horseshoe always lists its runs and lifts, open or not: none at all means
    # the tables moved, and 0/0 would be a wrong report, not a missing one
    if not run_rows or not lift_rows:
        raise ValueError("no run or lift rows found; page layout may have changed")
    runs_open = sum(_is_open_today(row) for row in run_rows)

    return SnowReport(
        resort_slug=SLUG,
        status=_status(alpine, runs_open),
        scraped_at=scraped_at,
        reported_at=_reported_at(soup),
        base_depth_cm=_base_depth_cm(alpine),
        new_snow_24h_cm=_snowfall_24h_cm(soup),
        runs_open=runs_open,
        runs_total=len(run_rows),
        lifts_open=sum(_is_open_today(row) for row in lift_rows),
        lifts_total=len(lift_rows),
    )


def _level(table):
    heading = table.select_one("th.run-level")
    return heading.get_text(" ", strip=True).lower() if heading else ""


def _status_rows(table):
    """Rows with a name cell plus at least one session cell. Skips note rows,
    e.g. a single cell spanning the table, which aren't runs or lifts."""
    return [row for row in table.select("tbody tr") if len(row.find_all("td")) >= 2]


def _is_open_today(row) -> bool:
    """Open if it's open in either the day or the night session."""
    statuses = set()
    for cell in row.find_all("td")[1:]:
        classes = set(cell.get("class", []))
        known = classes & {OPEN, CLOSED, NOT_AVAILABLE}
        if not known:
            name = row.td.get_text(strip=True) if row.td else "?"
            raise ValueError(f"unknown status class {sorted(classes)} for {name!r}")
        statuses |= known
    return OPEN in statuses


def _definition(section, label):
    """Text of the <dd> that follows <dt>label</dt>, or None."""
    for dt in section.select("dl.report-list dt"):
        if dt.get_text(strip=True).lower() == label.lower():
            dd = dt.find_next_sibling("dd")
            return dd.get_text(" ", strip=True) if dd else None
    return None


def _base_depth_cm(alpine):
    return first_amount(_definition(alpine, "Base Depth"))


def _snowfall_24h_cm(soup):
    data = soup.select_one("div.weather-entry.snowfall .measurement .data")
    return first_amount(data.get_text()) if data else None


def _reported_at(soup):
    """'Updated: Monday, December 21, 2026' -> midnight Toronto that day, in UTC."""
    updated = soup.select_one("div.updated")
    if updated is None:
        return None
    match = re.search(r"([A-Z][a-z]+ \d{1,2}, \d{4})", updated.get_text())
    if match is None:
        return None
    try:
        day = datetime.strptime(match.group(1), "%B %d, %Y").date()
    except ValueError:
        return None  # e.g. a typo like "Decembr": an optional field, so not worth failing the scrape
    return toronto_date_to_utc(day)


def _status(alpine, runs_open):
    if runs_open:
        return ResortStatus.OPEN
    hours = (_definition(alpine, "Hours") or "").lower()
    if "closed" in hours:
        return ResortStatus.CLOSED
    return ResortStatus.UNKNOWN
