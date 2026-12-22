from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

TORONTO = ZoneInfo("America/Toronto")


def toronto_date_to_utc(day: date) -> datetime:
    """A resort's report date (no time given) as midnight Toronto time, converted to UTC."""
    return datetime.combine(day, time(0, 0), tzinfo=TORONTO).astimezone(timezone.utc)
