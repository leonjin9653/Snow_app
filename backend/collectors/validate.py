"""Sanity checks for scraped snow reports (D11: all checks live here, none in the model).

validate() never changes a report. It returns a list of problems; an empty list
means the report looks fine. run_scrape.py marks a run 'suspicious' and skips
the insert when there are problems, so bad data never replaces good data.
"""

from datetime import timedelta

from collectors.snow_report import SnowReport

# Thresholds: proposed values, for Leon to confirm or adjust.
MAX_BASE_DEPTH_CM = 300       # Ontario bases rarely pass ~150 cm
MAX_NEW_SNOW_24H_CM = 100     # more than a metre in a day is almost certainly a parse error
MAX_NEW_SNOW_7D_CM = 250
MAX_DEPTH_JUMP_CM = 100       # change in base depth since the previous saved report
MAX_RUNS = 200                # the biggest Ontario resort has under 50 runs
MAX_LIFTS = 100

# Only a recent report is a fair baseline for the depth-jump check (Leon, Dec 25).
# Suspicious reports aren't saved, so with no window a real jump (e.g. 0 -> 120 cm
# on opening day) would compare against the stale 0 forever. With the window, the
# check stops applying once the last saved report is older than this.
DEPTH_JUMP_WINDOW = timedelta(hours=48)

# A resort can post tomorrow's date in the evening, which is "midnight tomorrow"
# after conversion, so allow this much before calling reported_at the future.
REPORTED_AT_SLACK = timedelta(days=1)

COUNT_FIELDS = [
    "base_depth_cm", "new_snow_24h_cm", "new_snow_7d_cm",
    "runs_open", "runs_total", "lifts_open", "lifts_total",
]


def validate(report: SnowReport, previous_base_depth_cm: int | None = None) -> list[str]:
    """previous_base_depth_cm: from this resort's last saved report within
    DEPTH_JUMP_WINDOW, or None to skip the jump check."""
    problems = []

    for field in COUNT_FIELDS:
        value = getattr(report, field)
        if value is not None and value < 0:
            problems.append(f"{field} is negative ({value})")

    problems += _open_not_above_total(report.runs_open, report.runs_total, "runs")
    problems += _open_not_above_total(report.lifts_open, report.lifts_total, "lifts")

    problems += _not_above(report.base_depth_cm, MAX_BASE_DEPTH_CM, "base_depth_cm")
    problems += _not_above(report.new_snow_24h_cm, MAX_NEW_SNOW_24H_CM, "new_snow_24h_cm")
    problems += _not_above(report.new_snow_7d_cm, MAX_NEW_SNOW_7D_CM, "new_snow_7d_cm")
    for field, limit in [("runs_open", MAX_RUNS), ("runs_total", MAX_RUNS),
                         ("lifts_open", MAX_LIFTS), ("lifts_total", MAX_LIFTS)]:
        problems += _not_above(getattr(report, field), limit, field)

    if report.base_depth_cm is not None and previous_base_depth_cm is not None:
        jump = abs(report.base_depth_cm - previous_base_depth_cm)
        if jump > MAX_DEPTH_JUMP_CM:
            problems.append(
                f"base_depth_cm jumped {jump} cm since the last report "
                f"({previous_base_depth_cm} -> {report.base_depth_cm})"
            )

    if (report.reported_at is not None
            and report.reported_at > report.scraped_at + REPORTED_AT_SLACK):
        problems.append("reported_at is more than a day after scraped_at")

    return problems


def _open_not_above_total(open_count, total, name):
    if open_count is not None and total is not None and open_count > total:
        return [f"{name}_open ({open_count}) is more than {name}_total ({total})"]
    return []


def _not_above(value, limit, name):
    if value is not None and value > limit:
        return [f"{name} is {value}, above the {limit} limit"]
    return []
