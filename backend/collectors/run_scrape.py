from datetime import datetime, timezone

from collectors import db, raw_store, validate
from collectors.adapters import moonstone


def scrape(adapter) -> None:
    started_at = datetime.now(timezone.utc)

    with db.connect() as conn:
        resort_id = db.get_resort_id(conn, adapter.SLUG)
        raw_path = None

        try:
            html = adapter.fetch()
            raw_path = _save_raw(adapter.SLUG, started_at, html)
            report = adapter.parse(html, scraped_at=started_at)
        except Exception as e:
            db.save_scrape_run(conn, resort_id, "snow_report", started_at,
                               datetime.now(timezone.utc), "failed", str(e), raw_path)
            print(f"{adapter.SLUG}: FAILED - {e}")
            return

        problems = validate.validate(report, db.get_latest_base_depth(conn, resort_id))
        if problems:
            message = "; ".join(problems)
            db.save_scrape_run(conn, resort_id, "snow_report", started_at,
                               datetime.now(timezone.utc), "suspicious", message, raw_path)
            print(f"{adapter.SLUG}: SUSPICIOUS - {message}")
            return

        run_id = db.save_scrape_run(conn, resort_id, "snow_report", started_at,
                                    datetime.now(timezone.utc), "success", None, raw_path)
        db.save_snow_report(conn, report, resort_id, run_id)
        print(f"{adapter.SLUG}: saved {report}")


def _save_raw(slug, fetched_at, content):
    """Saving the raw page is a nice-to-have: if it fails, log it and keep scraping."""
    try:
        return raw_store.save_raw(slug, fetched_at, content)
    except OSError as e:
        print(f"{slug}: could not save raw payload - {e}")
        return None


if __name__ == "__main__":
    scrape(moonstone)
