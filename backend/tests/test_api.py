"""API tests: the routes run for real, but the database connection and queries are fakes."""

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app import queries
from app.database import get_conn
from app.main import app

SCRAPED = datetime(2026, 12, 25, 18, 0, tzinfo=timezone.utc)
HOUR = datetime(2026, 12, 25, 17, 0, tzinfo=timezone.utc)

RESORT = {"id": 2, "slug": "horseshoe", "name": "Horseshoe Resort",
          "latitude": 44.55, "longitude": -79.67, "website_url": "https://example.com/"}
REPORT = {"scraped_at": SCRAPED, "reported_at": None, "status": "open",
          "base_depth_cm": 40, "new_snow_24h_cm": 5, "new_snow_7d_cm": None,
          "runs_open": 10, "runs_total": 25, "lifts_open": 3, "lifts_total": 6}
NO_REPORT = {key: None for key in REPORT}
WEATHER = {"weather_valid_at": HOUR, "temperature_c": -4.5, "precipitation_mm": 0.0,
           "snowfall_cm": 0.2, "wind_kmh": 18.0}
NO_WEATHER = {key: None for key in WEATHER}
SNOW_24H = {"snowfall_24h_cm": 1.5}      # list query only
DETAIL_EXTRA = {"report_url": None, "pricing_url": None, "hours_text": None, "notes": None}
FORECAST = [{"valid_at": HOUR, "temperature_c": -5.0, "precipitation_mm": 0.0,
             "snowfall_cm": 1.0, "wind_kmh": 20.0}]


@pytest.fixture
def client():
    # Without `with TestClient(...)`, the lifespan (which opens the real pool) never runs
    app.dependency_overrides[get_conn] = lambda: "fake-conn"
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_list_nests_report_and_weather(client, monkeypatch):
    monkeypatch.setattr(queries, "list_resorts",
                        lambda conn: [RESORT | REPORT | WEATHER | SNOW_24H])

    body = client.get("/resorts").json()

    assert len(body) == 1
    resort = body[0]
    assert resort["slug"] == "horseshoe"
    assert "id" not in resort  # internal, not part of the API
    assert resort["latest_report"]["status"] == "open"
    assert resort["latest_report"]["runs_open"] == 10
    assert resort["latest_report"]["new_snow_7d_cm"] is None
    assert resort["weather"]["valid_at"] == "2026-12-25T17:00:00Z"
    assert resort["weather"]["snowfall_cm"] == 0.2
    assert resort["snowfall_24h_cm"] == 1.5


def test_list_resort_without_data_has_nulls(client, monkeypatch):
    monkeypatch.setattr(queries, "list_resorts",
                        lambda conn: [RESORT | NO_REPORT | NO_WEATHER
                                      | {"snowfall_24h_cm": None}])

    resort = client.get("/resorts").json()[0]

    assert resort["latest_report"] is None
    assert resort["weather"] is None
    assert resort["snowfall_24h_cm"] is None  # no observations: not reported, never 0


def test_list_keeps_a_real_zero_snowfall(client, monkeypatch):
    # Open-Meteo measured and no snow fell: that's 0, not "not reported"
    monkeypatch.setattr(queries, "list_resorts",
                        lambda conn: [RESORT | REPORT | WEATHER | {"snowfall_24h_cm": 0.0}])

    assert client.get("/resorts").json()[0]["snowfall_24h_cm"] == 0.0


def test_list_rounds_float_noise_in_snowfall(client, monkeypatch):
    # The column is REAL, so Postgres sums come back like 1.3299999
    monkeypatch.setattr(queries, "list_resorts",
                        lambda conn: [RESORT | REPORT | WEATHER
                                      | {"snowfall_24h_cm": 1.3299999}])

    assert client.get("/resorts").json()[0]["snowfall_24h_cm"] == 1.33


def test_detail_includes_forecast(client, monkeypatch):
    asked = {}

    def get_resort(conn, slug):
        asked["slug"] = slug
        return RESORT | DETAIL_EXTRA | REPORT | WEATHER

    def get_forecast(conn, resort_id):
        asked["resort_id"] = resort_id
        return FORECAST

    monkeypatch.setattr(queries, "get_resort", get_resort)
    monkeypatch.setattr(queries, "get_forecast", get_forecast)

    response = client.get("/resorts/horseshoe")

    assert response.status_code == 200
    body = response.json()
    assert asked == {"slug": "horseshoe", "resort_id": 2}
    assert body["latest_report"]["base_depth_cm"] == 40
    assert body["pricing_url"] is None
    assert "snowfall_24h_cm" not in body  # list-only field
    assert body["forecast"] == [{"valid_at": "2026-12-25T17:00:00Z", "temperature_c": -5.0,
                                 "precipitation_mm": 0.0, "snowfall_cm": 1.0,
                                 "wind_kmh": 20.0}]


def test_unknown_slug_is_404(client, monkeypatch):
    monkeypatch.setattr(queries, "get_resort", lambda conn, slug: None)

    response = client.get("/resorts/nope")

    assert response.status_code == 404
    assert response.json() == {"detail": "No active resort with slug 'nope'"}


def test_cors_allows_the_vite_dev_server(client, monkeypatch):
    monkeypatch.setattr(queries, "list_resorts", lambda conn: [])

    allowed = client.get("/resorts", headers={"Origin": "http://localhost:5173"})
    other = client.get("/resorts", headers={"Origin": "https://evil.example"})

    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in other.headers


def test_health_needs_no_database(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_health_answers_head_for_uptime_monitors(client):
    assert client.head("/health").status_code == 200
