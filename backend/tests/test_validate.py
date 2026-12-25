from datetime import datetime, timedelta, timezone

import pytest

from collectors.snow_report import ResortStatus, SnowReport
from collectors.validate import validate

NOW = datetime(2027, 1, 10, 15, 0, tzinfo=timezone.utc)


def report(**fields):
    defaults = dict(resort_slug="test", status=ResortStatus.OPEN, scraped_at=NOW)
    return SnowReport(**(defaults | fields))


def test_good_report_has_no_problems():
    good = report(base_depth_cm=60, new_snow_24h_cm=5, new_snow_7d_cm=20,
                  runs_open=30, runs_total=37, lifts_open=10, lifts_total=12)
    assert validate(good, previous_base_depth_cm=55) == []


def test_all_none_is_fine():
    # Missing values are None, and None is never a problem by itself
    assert validate(report(status=ResortStatus.UNKNOWN)) == []


def test_closed_with_zero_depth_is_fine():
    # Moonstone's live page in December: "Base Depth: 0" while closed
    assert validate(report(status=ResortStatus.CLOSED, base_depth_cm=0, runs_open=0)) == []


def test_negative_value():
    problems = validate(report(base_depth_cm=-5))
    assert problems == ["base_depth_cm is negative (-5)"]


def test_more_runs_open_than_exist():
    problems = validate(report(runs_open=40, runs_total=37))
    assert problems == ["runs_open (40) is more than runs_total (37)"]


def test_more_lifts_open_than_exist():
    problems = validate(report(lifts_open=13, lifts_total=12))
    assert problems == ["lifts_open (13) is more than lifts_total (12)"]


def test_open_count_without_total_is_fine():
    assert validate(report(runs_open=12)) == []


def test_impossible_depth():
    assert validate(report(base_depth_cm=900)) == ["base_depth_cm is 900, above the 300 limit"]


def test_impossible_new_snow():
    assert validate(report(new_snow_24h_cm=150)) == ["new_snow_24h_cm is 150, above the 100 limit"]


def test_depth_jump_since_last_report():
    problems = validate(report(base_depth_cm=250), previous_base_depth_cm=50)
    assert problems == ["base_depth_cm jumped 200 cm since the last report (50 -> 250)"]


def test_small_depth_change_is_fine():
    assert validate(report(base_depth_cm=80), previous_base_depth_cm=60) == []


def test_no_previous_report_skips_jump_check():
    assert validate(report(base_depth_cm=120), previous_base_depth_cm=None) == []


def test_tomorrows_date_posted_in_the_evening_is_fine():
    # Scraped 9 PM Toronto; the page already says tomorrow = midnight, 3 h later
    assert validate(report(reported_at=NOW + timedelta(hours=3))) == []


def test_reported_at_exactly_one_day_ahead_is_fine():
    assert validate(report(reported_at=NOW + timedelta(days=1))) == []


def test_reported_at_more_than_a_day_ahead():
    problems = validate(report(reported_at=NOW + timedelta(days=1, minutes=1)))
    assert problems == ["reported_at is more than a day after scraped_at"]


@pytest.mark.parametrize("field, limit", [
    ("runs_total", 200), ("runs_open", 200), ("lifts_total", 100), ("lifts_open", 100),
])
def test_impossible_run_and_lift_counts(field, limit):
    assert validate(report(**{field: limit})) == []
    assert validate(report(**{field: 3_000_000_000})) == [
        f"{field} is 3000000000, above the {limit} limit"]


def test_several_problems_are_all_reported():
    problems = validate(report(runs_open=50, runs_total=37, lifts_open=-1))
    assert len(problems) == 2
