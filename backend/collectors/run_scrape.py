import sys
import time
from datetime import datetime, timezone

from collectors import db, raw_store, validate
from collectors.adapters import horseshoe, moonstone, snow_valley

ADAPTERS = [moonstone, horseshoe, snow_valley]
DELAY_BETWEEN_RESORTS_S = 10  # politeness: some resorts ask for a 10 s crawl delay


def scrape_all(adapters=ADAPTERS, delay=DELAY_BETWEEN_RESORTS_S) -> None:
    for i, adapter in enumerate(adapters):
        if i > 0:
            time.sleep(delay)
        try:
            scrape(adapter)
        except Exception as e:
            # e.g. the resort isn't in the database yet; keep going with the others
            print(f"{adapter.SLUG}: ERROR - {e}")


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
    # No argument: scrape every resort. With slugs: only those, e.g. `horseshoe`.
    by_slug = {a.SLUG: a for a in ADAPTERS}
    wanted = sys.argv[1:]
    unknown = [s for s in wanted if s not in by_slug]
    if unknown:
        sys.exit(f"Unknown slug(s) {unknown}. Use any of: {', '.join(by_slug)}")
    scrape_all([by_slug[s] for s in wanted] if wanted else ADAPTERS)
