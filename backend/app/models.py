"""Shapes of the API's JSON responses (separate from the collectors' SnowReport)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, field_validator


class ReportOut(BaseModel):
    """The newest snow report for a resort."""
    scraped_at: datetime                 # when we fetched it
    reported_at: datetime | None         # the date on the resort's own page, if any
    status: Literal["open", "closed", "unknown"]
    base_depth_cm: int | None
    new_snow_24h_cm: int | None
    new_snow_7d_cm: int | None
    runs_open: int | None
    runs_total: int | None
    lifts_open: int | None
    lifts_total: int | None


class WeatherHour(BaseModel):
    """One hour of weather: a past observation or a forecast hour."""
    valid_at: datetime
    temperature_c: float | None
    precipitation_mm: float | None
    snowfall_cm: float | None
    wind_kmh: float | None


class Resort(BaseModel):
    """Fields shared by the list and the detail endpoints."""
    slug: str
    name: str
    latitude: float
    longitude: float
    website_url: str | None
    latest_report: ReportOut | None      # None: no report scraped yet
    weather: WeatherHour | None          # None: no observation yet

    @classmethod
    def from_row(cls, row: dict) -> "Resort":
        return cls(**row, **_nested_from_row(row))


class ResortListItem(Resort):
    """One item of GET /resorts: Resort plus snow that fell in the last 24 h.

    List-only, because only LIST_SQL computes it; the panel reads it from the list.
    """
    snowfall_24h_cm: float | None        # None: no observations in the last 24 h

    @field_validator("snowfall_24h_cm")
    @classmethod
    def _round(cls, value: float | None) -> float | None:
        # The column is REAL, so sums come back like 1.3299999
        return None if value is None else round(value, 2)


class ResortDetail(Resort):
    """GET /resorts/{slug}: everything in Resort, plus links, hours and the forecast."""
    report_url: str | None
    pricing_url: str | None
    hours_text: str | None
    notes: str | None
    forecast: list[WeatherHour]          # newest forecast run, next 72 h, oldest hour first

    @classmethod
    def from_row(cls, row: dict, forecast: list[dict]) -> "ResortDetail":
        return cls(**row, **_nested_from_row(row), forecast=forecast)


def _nested_from_row(row: dict) -> dict:
    """The SQL returns one flat row; group its report and weather columns.

    scraped_at and valid_at are NOT NULL in their tables, so NULL here means
    the LEFT JOIN found no row at all.
    """
    report = None
    if row["scraped_at"] is not None:
        report = ReportOut(**row)

    weather = None
    if row["weather_valid_at"] is not None:
        weather = WeatherHour(**row, valid_at=row["weather_valid_at"])

    return {"latest_report": report, "weather": weather}
