import sys
import time
from datetime import datetime, timezone

import httpx

from collectors import db, raw_store, validate
from collectors.adapters import horseshoe, moonstone, snow_valley

ADAPTERS = [moonstone, horseshoe, snow_valley]
DELAY_BETWEEN_RESORTS_S = 10  # politeness: some resorts ask for a 10 s crawl delay
# Response headers worth keeping when a site refuses a request (cf-* come from Cloudflare)
EVIDENCE_HEADERS = ("server", "cf-ray", "cf-mitigated")


def scrape_all(adapters=ADAPTERS, delay=DELAY_BETWEEN_RESORTS_S) -> list[str]:
    """Scrape every adapter. Returns the slugs that did not end in "success"."""
    not_ok = []
    for i, adapter in enumerate(adapters):
        if i > 0:
            time.sleep(delay)
        try:
            status = scrape(adapter)
        except Exception as e:
            # e.g. the resort isn't in the database yet; keep going with the others
            print(f"{adapter.SLUG}: ERROR - {e}")
            status = "error"
        if status != "success":
            not_ok.append(adapter.SLUG)
    return not_ok


def scrape(adapter) -> str:
    """Scrape one resort and log the run. Returns "success", "failed" or "suspicious"."""
    started_at = datetime.now(timezone.utc)

    with db.connect() as conn:
        resort_id = db.get_resort_id(conn, adapter.SLUG)
        raw_path = None

        try:
            html = adapter.fetch()
            raw_path = _save_raw(adapter.SLUG, started_at, html)
            report = adapter.parse(html, scraped_at=started_at)
        except Exception as e:
            if isinstance(e, httpx.HTTPStatusError):
                # Keep the error page as well: it shows *why* the site refused us
                raw_path = _save_raw(adapter.SLUG, started_at, e.response.text)
            message = _describe_error(e)
            db.save_scrape_run(conn, resort_id, "snow_report", started_at,
                               datetime.now(timezone.utc), "failed", message, raw_path)
            print(f"{adapter.SLUG}: FAILED - {message}")
            return "failed"

        previous_depth = db.get_latest_base_depth(
            conn, resort_id, since=started_at - validate.DEPTH_JUMP_WINDOW)
        problems = validate.validate(report, previous_depth)
        if problems:
            message = "; ".join(problems)
            db.save_scrape_run(conn, resort_id, "snow_report", started_at,
                               datetime.now(timezone.utc), "suspicious", message, raw_path)
            print(f"{adapter.SLUG}: SUSPICIOUS - {message}")
            return "suspicious"

        try:
            # The run row and its report are saved together or not at all, so there's
            # never a "success" run without a report (or a report without its run)
            with conn.transaction():
                run_id = db.save_scrape_run(conn, resort_id, "snow_report", started_at,
                                            datetime.now(timezone.utc), "success", None,
                                            raw_path)
                db.save_snow_report(conn, report, resort_id, run_id)
        except Exception as e:
            # Both rows were rolled back; still log the attempt
            message = f"could not save the report: {_describe_error(e)}"
            db.save_scrape_run(conn, resort_id, "snow_report", started_at,
                               datetime.now(timezone.utc), "failed", message, raw_path)
            print(f"{adapter.SLUG}: FAILED - {message}")
            return "failed"

        print(f"{adapter.SLUG}: saved {report}")
        return "success"


def _describe_error(e: Exception) -> str:
    """For HTTP errors, add the response headers that show who blocked us and why."""
    if not isinstance(e, httpx.HTTPStatusError):
        return str(e)
    response = e.response
    message = f"HTTP {response.status_code} from {e.request.url}"
    details = [f"{name}={response.headers[name]}"
               for name in EVIDENCE_HEADERS if name in response.headers]
    if details:
        message += f" ({', '.join(details)})"
    return message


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
    not_ok = scrape_all([by_slug[s] for s in wanted] if wanted else ADAPTERS)
    if not_ok:
        # A non-zero exit marks the GitHub Actions run as failed, which emails the owner
        sys.exit(f"Not every resort succeeded: {', '.join(not_ok)}")
