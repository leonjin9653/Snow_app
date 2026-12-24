"""Tests for run_weather.run(), with the database and the Open-Meteo call replaced by fakes."""

from contextlib import nullcontext

from collectors import run_weather


def test_run_returns_the_resorts_that_failed(monkeypatch):
    resorts = [(1, "good", 44.0, -79.0), (2, "bad", 45.0, -80.0)]
    runs = []

    def fetch(latitude, longitude, past_hours, forecast_hours):
        if latitude == 45.0:
            raise ConnectionError("timeout")
        return {}

    monkeypatch.setattr(run_weather.db, "connect", lambda: nullcontext(object()))
    monkeypatch.setattr(run_weather.db, "get_active_resorts", lambda conn: resorts)
    monkeypatch.setattr(run_weather.db, "save_scrape_run",
                        lambda conn, resort_id, source, started, finished, status, error=None:
                        runs.append((resort_id, status)))
    monkeypatch.setattr(run_weather.db, "save_observations", lambda *args: None)
    monkeypatch.setattr(run_weather.weather, "fetch", fetch)
    monkeypatch.setattr(run_weather.weather, "parse", lambda data, fetched_at: [])

    assert run_weather.run("observations") == ["bad"]
    assert runs == [(1, "success"), (2, "failed")]


def test_observations_backfill_a_full_day():
    # GitHub's cron can skip hours; a short look-back leaves permanent gaps
    assert run_weather.MODES["observations"]["past_hours"] >= 24
