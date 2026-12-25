import sys
from datetime import datetime, timezone

from collectors import db, weather

# Observations look back 24 h, not just since the last run: GitHub's cron sometimes
# drops runs for hours, and re-saving an hour is safe (the insert is an upsert).
MODES = {
    "observations": {"source": "weather_observations", "past_hours": 24, "forecast_hours": 1},
    "forecast": {"source": "weather_forecast", "past_hours": 1, "forecast_hours": 72},
}


def run(mode: str) -> list[str]:
    """Fetch weather for every active resort. Returns the slugs whose fetch failed."""
    settings = MODES[mode]
    failed = []

    with db.connect() as conn:
        for resort_id, slug, latitude, longitude in db.get_active_resorts(conn):
            started_at = datetime.now(timezone.utc)

            try:
                data = weather.fetch(latitude, longitude,
                                     settings["past_hours"], settings["forecast_hours"])
                rows = weather.parse(data, fetched_at=started_at)
                if mode == "observations":
                    keep = [o for o in rows if not o.is_forecast]
                else:
                    keep = [o for o in rows if o.is_forecast]

                # This resort's rows and its run log are saved together or not at all.
                # A failure here undoes only this resort, then the loop carries on.
                with conn.transaction():
                    db.save_scrape_run(conn, resort_id, settings["source"], started_at,
                                       datetime.now(timezone.utc), "success")
                    if mode == "observations":
                        db.save_observations(conn, keep, resort_id, started_at)
                    else:
                        db.save_forecasts(conn, keep, resort_id, started_at)
            except Exception as e:
                message = f"{type(e).__name__}: {e}"
                db.save_scrape_run(conn, resort_id, settings["source"], started_at,
                                   datetime.now(timezone.utc), "failed", message)
                print(f"{slug}: FAILED - {message}")
                failed.append(slug)
                continue

            print(f"{slug}: saved {len(keep)} {mode} rows")

    return failed


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "observations"
    if mode not in MODES:
        sys.exit(f"Unknown mode {mode!r}. Use one of: {', '.join(MODES)}")
    failed = run(mode)
    if failed:
        # A non-zero exit marks the GitHub Actions run as failed, which emails the owner
        sys.exit(f"Weather fetch failed for: {', '.join(failed)}")