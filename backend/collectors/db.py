import os

import psycopg
from dotenv import load_dotenv

from collectors.snow_report import SnowReport

load_dotenv() 


def connect() -> psycopg.Connection:
    # autocommit: every statement is saved as soon as it runs, unless the caller
    # groups statements with `with conn.transaction():` (all saved, or none).
    # That way one resort's failure can't undo another resort's saved rows.
    return psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)


def get_resort(conn, slug: str) -> tuple[int, bool]:
    """(id, active) for a resort slug."""
    row = conn.execute("SELECT id, active FROM resorts WHERE slug = %s", (slug,)).fetchone()
    if row is None:
        raise ValueError(f"No resort with slug {slug!r}. Did you run seed.sql?")
    return row[0], row[1]


def save_scrape_run(conn, resort_id, source, started_at, finished_at, status,
                    error_message=None, raw_payload_path=None) -> int:
    row = conn.execute(
        """
        INSERT INTO scrape_runs (resort_id, source, started_at, finished_at, status,
                                 error_message, raw_payload_path)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """,
        (resort_id, source, started_at, finished_at, status, error_message, raw_payload_path),
    ).fetchone()
    return row[0]


def save_snow_report(conn, report: SnowReport, resort_id: int, scrape_run_id: int) -> None:
    conn.execute(
        """
        INSERT INTO snow_reports (
            resort_id, scrape_run_id, scraped_at, reported_at, status,
            base_depth_cm, new_snow_24h_cm, new_snow_7d_cm,
            runs_open, runs_total, lifts_open, lifts_total
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            resort_id, scrape_run_id, report.scraped_at, report.reported_at, report.status.value,
            report.base_depth_cm, report.new_snow_24h_cm, report.new_snow_7d_cm,
            report.runs_open, report.runs_total, report.lifts_open, report.lifts_total,
        ),
    )

def get_latest_base_depth(conn, resort_id: int, since) -> int | None:
    """Base depth from this resort's most recent report saved at or after `since`,
    or None if there isn't one."""
    row = conn.execute(
        """
        SELECT base_depth_cm
        FROM snow_reports
        WHERE resort_id = %s
          AND scraped_at >= %s
        ORDER BY scraped_at DESC
        LIMIT 1
        """,
        (resort_id, since),
    ).fetchone()
    return row[0] if row else None


def get_active_resorts(conn) -> list[tuple]:
    return conn.execute(
        "SELECT id, slug, latitude, longitude FROM resorts WHERE active ORDER BY slug"
    ).fetchall()


def save_observations(conn, observations, resort_id: int, fetched_at) -> None:
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO weather_observations (
                resort_id, fetched_at, valid_at,
                temperature_c, precipitation_mm, snowfall_cm, wind_kmh, is_forecast
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, false)
            ON CONFLICT (resort_id, valid_at) WHERE NOT is_forecast
            DO UPDATE SET
                fetched_at       = EXCLUDED.fetched_at,
                temperature_c    = EXCLUDED.temperature_c,
                precipitation_mm = EXCLUDED.precipitation_mm,
                snowfall_cm      = EXCLUDED.snowfall_cm,
                wind_kmh         = EXCLUDED.wind_kmh
            """,
            [
                (resort_id, fetched_at, o.valid_at,
                 o.temperature_c, o.precipitation_mm, o.snowfall_cm, o.wind_kmh)
                for o in observations
            ],
        )


def save_forecasts(conn, forecasts, resort_id: int, fetched_at) -> None:
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO weather_observations (
                resort_id, fetched_at, valid_at,
                temperature_c, precipitation_mm, snowfall_cm, wind_kmh, is_forecast
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, true)
            """,
            [
                (resort_id, fetched_at, o.valid_at,
                 o.temperature_c, o.precipitation_mm, o.snowfall_cm, o.wind_kmh)
                for o in forecasts
            ],
        )