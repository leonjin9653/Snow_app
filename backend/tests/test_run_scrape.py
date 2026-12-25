"""Tests for the scrape() flow, with the database and disk replaced by fakes."""

from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import httpx
import pytest

from collectors import run_scrape


@pytest.fixture
def fake_db(monkeypatch, fake_conn):
    calls = SimpleNamespace(runs=fake_conn.track([]), reports=fake_conn.track([]))

    def save_scrape_run(conn, resort_id, source, started_at, finished_at, status,
                        error_message=None, raw_payload_path=None):
        calls.runs.append({"status": status, "error": error_message, "raw": raw_payload_path})
        return 99

    monkeypatch.setattr(run_scrape.db, "connect", lambda: nullcontext(fake_conn))
    monkeypatch.setattr(run_scrape.db, "get_resort", lambda conn, slug: (1, True))
    monkeypatch.setattr(run_scrape.db, "save_scrape_run", save_scrape_run)
    monkeypatch.setattr(run_scrape.db, "save_snow_report",
                        lambda conn, report, resort_id, run_id: calls.reports.append(report))
    monkeypatch.setattr(run_scrape.db, "get_latest_base_depth",
                        lambda conn, resort_id, since: None)
    monkeypatch.setattr(run_scrape.raw_store, "save_raw",
                        lambda slug, fetched_at, content: f"{slug}/raw.html")
    monkeypatch.setattr(run_scrape.validate, "validate", lambda report, previous: [])
    return calls


def make_adapter(fetch, parse):
    return SimpleNamespace(SLUG="test", fetch=fetch, parse=parse)


def test_success_saves_report_and_raw_path(fake_db):
    adapter = make_adapter(lambda: "<html>", lambda html, scraped_at: "REPORT")
    run_scrape.scrape(adapter)

    assert fake_db.runs == [{"status": "success", "error": None, "raw": "test/raw.html"}]
    assert fake_db.reports == ["REPORT"]


def test_parse_failure_keeps_raw_page_and_writes_no_report(fake_db):
    def bad_parse(html, scraped_at):
        raise ValueError("layout changed")

    run_scrape.scrape(make_adapter(lambda: "<html>", bad_parse))

    assert fake_db.runs == [{"status": "failed", "error": "ValueError: layout changed",
                             "raw": "test/raw.html"}]
    assert fake_db.reports == []


def test_fetch_failure_has_no_raw_page(fake_db):
    def bad_fetch():
        raise ConnectionError("timeout")

    run_scrape.scrape(make_adapter(bad_fetch, lambda html, scraped_at: "REPORT"))

    assert fake_db.runs == [{"status": "failed", "error": "ConnectionError: timeout", "raw": None}]


def test_error_without_a_message_still_names_its_type(fake_db):
    def bad_fetch():
        raise ConnectionError()

    run_scrape.scrape(make_adapter(bad_fetch, lambda html, scraped_at: "REPORT"))

    assert fake_db.runs[0]["error"] == "ConnectionError: "


def test_http_error_keeps_error_page_and_headers(fake_db, monkeypatch):
    saved = []
    monkeypatch.setattr(run_scrape.raw_store, "save_raw",
                        lambda slug, fetched_at, content: saved.append(content) or "test/403.html")

    def blocked_fetch():
        request = httpx.Request("GET", "https://example.com/report")
        response = httpx.Response(403, request=request, text="<html>Access denied</html>",
                                  headers={"server": "cloudflare", "cf-ray": "abc123-YYZ"})
        response.raise_for_status()

    run_scrape.scrape(make_adapter(blocked_fetch, lambda html, scraped_at: "REPORT"))

    assert saved == ["<html>Access denied</html>"]
    assert fake_db.runs == [{
        "status": "failed",
        "error": "HTTP 403 from https://example.com/report (server=cloudflare, cf-ray=abc123-YYZ)",
        "raw": "test/403.html",
    }]
    assert fake_db.reports == []


def test_failed_report_insert_still_logs_the_attempt(fake_db, monkeypatch):
    def insert_fails(conn, report, resort_id, run_id):
        raise ValueError("integer out of range")

    monkeypatch.setattr(run_scrape.db, "save_snow_report", insert_fails)
    status = run_scrape.scrape(make_adapter(lambda: "<html>", lambda h, scraped_at: "REPORT"))

    # The "success" row was rolled back with the report; a "failed" row replaces it
    assert status == "failed"
    assert fake_db.runs == [{"status": "failed",
                             "error": "could not save the report: "
                                      "ValueError: integer out of range",
                             "raw": "test/raw.html"}]


def test_suspicious_report_is_logged_but_not_saved(fake_db, monkeypatch):
    monkeypatch.setattr(run_scrape.validate, "validate",
                        lambda report, previous: ["runs_open (9) is more than runs_total (5)"])
    run_scrape.scrape(make_adapter(lambda: "<html>", lambda html, scraped_at: "REPORT"))

    assert fake_db.runs == [{"status": "suspicious",
                             "error": "runs_open (9) is more than runs_total (5)",
                             "raw": "test/raw.html"}]
    assert fake_db.reports == []


def test_scrape_all_continues_after_an_error(fake_db, monkeypatch):
    def get_resort(conn, slug):
        if slug == "missing":
            raise ValueError("No resort with slug 'missing'")
        return 1, True

    monkeypatch.setattr(run_scrape.db, "get_resort", get_resort)
    missing = SimpleNamespace(SLUG="missing", fetch=lambda: "", parse=lambda h, scraped_at: "X")
    good = make_adapter(lambda: "<html>", lambda html, scraped_at: "REPORT")

    not_ok = run_scrape.scrape_all([missing, good], delay=0)

    assert fake_db.reports == ["REPORT"]
    assert not_ok == ["missing"]


def test_scrape_returns_its_status(fake_db, monkeypatch):
    good = make_adapter(lambda: "<html>", lambda html, scraped_at: "REPORT")
    assert run_scrape.scrape(good) == "success"

    def bad_fetch():
        raise ConnectionError("timeout")
    assert run_scrape.scrape(make_adapter(bad_fetch, lambda h, scraped_at: "X")) == "failed"

    monkeypatch.setattr(run_scrape.validate, "validate", lambda report, previous: ["odd"])
    assert run_scrape.scrape(good) == "suspicious"


def test_scrape_all_reports_failed_and_suspicious_but_not_success(fake_db, monkeypatch):
    statuses = {"a": "success", "b": "failed", "c": "suspicious"}
    monkeypatch.setattr(run_scrape, "scrape", lambda adapter: statuses[adapter.SLUG])
    adapters = [SimpleNamespace(SLUG=slug) for slug in statuses]

    assert run_scrape.scrape_all(adapters, delay=0) == ["b", "c"]


def test_depth_baseline_only_looks_back_48_hours(fake_db, monkeypatch):
    asked = {}

    def get_latest_base_depth(conn, resort_id, since):
        asked["since"] = since
        return None

    monkeypatch.setattr(run_scrape.db, "get_latest_base_depth", get_latest_base_depth)
    monkeypatch.setattr(run_scrape, "datetime", FrozenDatetime)
    run_scrape.scrape(make_adapter(lambda: "<html>", lambda html, scraped_at: "REPORT"))

    assert asked["since"] == FrozenDatetime.FIXED - timedelta(hours=48)


class FrozenDatetime(datetime):
    FIXED = datetime(2027, 1, 10, 15, 0, tzinfo=timezone.utc)

    @classmethod
    def now(cls, tz=None):
        return cls.FIXED


def test_inactive_resort_is_skipped_without_fetching(fake_db, monkeypatch):
    monkeypatch.setattr(run_scrape.db, "get_resort", lambda conn, slug: (1, False))

    def fetch():
        raise AssertionError("an inactive resort must not be fetched")

    adapter = make_adapter(fetch, lambda html, scraped_at: "REPORT")
    assert run_scrape.scrape(adapter) == "skipped"
    assert run_scrape.scrape_all([adapter], delay=0) == []  # skipping isn't a failure
    assert fake_db.runs == []


def test_every_adapter_has_a_unique_slug():
    slugs = [a.SLUG for a in run_scrape.ADAPTERS]
    assert len(slugs) == len(set(slugs))


def test_raw_save_error_does_not_stop_scrape(fake_db, monkeypatch):
    def disk_full(slug, fetched_at, content):
        raise OSError("disk full")

    monkeypatch.setattr(run_scrape.raw_store, "save_raw", disk_full)
    run_scrape.scrape(make_adapter(lambda: "<html>", lambda html, scraped_at: "REPORT"))

    assert fake_db.runs == [{"status": "success", "error": None, "raw": None}]
    assert fake_db.reports == ["REPORT"]
