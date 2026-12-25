import re
from datetime import datetime

import httpx
from bs4 import BeautifulSoup

from collectors.numbers import first_amount
from collectors.snow_report import ResortStatus, SnowReport
from collectors.timeutil import toronto_date_to_utc

SLUG = "snow-valley"
# The print version of the conditions page: same data, much simpler HTML.
REPORT_URL = "https://www.skisnowvalley.com/plan/weather-webcams/print/"
USER_AGENT = "SouthernOntarioSnowMap/0.1 (student project; lrjin@uwaterloo.ca)"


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
    table = _report_table(soup)
    if "base depth" not in table:
        raise ValueError("report table not found; page layout may have changed")

    runs_open, runs_total = _open_and_total(soup, "Runs")
    lifts_open, lifts_total = _open_and_total(soup, "Lifts")

    return SnowReport(
        resort_slug=SLUG,
        status=_status(table, runs_open),
        scraped_at=scraped_at,
        reported_at=_reported_at(table.get("report date")),
        base_depth_cm=_cm(table.get("base depth")),
        new_snow_24h_cm=_cm(table.get("new snow")),
        runs_open=runs_open,
        runs_total=runs_total,
        lifts_open=lifts_open,
        lifts_total=lifts_total,
    )


def _report_table(soup) -> dict[str, str]:
    """Two-column rows like 'Base Depth | 0cm' as {'base depth': '0cm'}.

    Keys are lowercased with any trailing ':' removed. The first occurrence wins.
    """
    table = {}
    for row in soup.select("tr.uael-table-row"):
        cells = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
        if len(cells) == 2:
            key = cells[0].rstrip(":").strip().lower()
            table.setdefault(key, cells[1])
    return table


def _open_and_total(soup, name):
    """Read a row like 'Runs | 0/21 open' and return (0, 21)."""
    for row in soup.select("div.lead-row"):
        label = row.select_one(".lead-name")
        count = row.select_one(".lead-count")
        if label and count and label.get_text(strip=True).lower() == name.lower():
            match = re.search(r"(\d+)\s*/\s*(\d+)", count.get_text())
            if match:
                return int(match.group(1)), int(match.group(2))
    raise ValueError(f"'{name}' open/total count not found; page layout may have changed")


def _cm(text):
    return first_amount(text, unit="cm")


def _reported_at(text):
    """'December 11, 2026' -> midnight Toronto that day, in UTC."""
    if not text:
        return None
    try:
        return toronto_date_to_utc(datetime.strptime(text.strip(), "%B %d, %Y").date())
    except ValueError:
        return None


def _status(table, runs_open):
    if runs_open:
        return ResortStatus.OPEN
    skiing = table.get("skiing & boarding", "").lower()
    # Whole words only: "Opening Dec 26" or "Reopens Saturday" mean not open yet
    if re.search(r"\bclosed\b", skiing):
        return ResortStatus.CLOSED
    if re.search(r"\bopen\b", skiing):
        return ResortStatus.OPEN
    return ResortStatus.UNKNOWN
