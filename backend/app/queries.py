"""SQL behind the API. Each function takes an open connection and returns dict rows.

"Latest" always means newest scraped_at / valid_at, never reported_at: the
resort's own date can be NULL (and NULLs sort first with DESC) or stay the same
for days.

rn = 1 sits in each LEFT JOIN's ON clause, not in WHERE: a resort with no report
or weather yet still gets its row, with NULLs in those columns.

snow_24h needs no rn: GROUP BY already gives one row per resort. A resort with no
observations in the last 24 h gets NULL from the LEFT JOIN, never 0.
"""

LIST_SQL = """
WITH latest_report AS (
    SELECT
        resort_id, scraped_at, reported_at, status,
        base_depth_cm, new_snow_24h_cm, new_snow_7d_cm,
        runs_open, runs_total, lifts_open, lifts_total,
        ROW_NUMBER() OVER (
            PARTITION BY resort_id
            ORDER BY scraped_at DESC, id DESC
        ) AS rn
    FROM snow_reports
),
latest_obs AS (
    SELECT
        resort_id, valid_at,
        temperature_c, precipitation_mm, snowfall_cm, wind_kmh,
        ROW_NUMBER() OVER (
            PARTITION BY resort_id
            ORDER BY valid_at DESC
        ) AS rn
    FROM weather_observations
    WHERE is_forecast = false
      AND valid_at <= NOW()
),
snow_24h AS (
    SELECT
        resort_id,
        SUM(snowfall_cm) AS snow_24h_cm
    FROM weather_observations
    WHERE is_forecast = false
      AND valid_at > NOW() - INTERVAL '24 hours'
      AND valid_at <= NOW()
    GROUP BY resort_id
)
SELECT
    r.id, r.slug, r.name, r.latitude, r.longitude, r.website_url,
    lr.scraped_at, lr.reported_at, lr.status,
    lr.base_depth_cm, lr.new_snow_24h_cm, lr.new_snow_7d_cm,
    lr.runs_open, lr.runs_total, lr.lifts_open, lr.lifts_total,
    lo.valid_at AS weather_valid_at,
    lo.temperature_c, lo.precipitation_mm, lo.snowfall_cm, lo.wind_kmh,
    s24.snow_24h_cm AS snowfall_24h_cm
FROM resorts AS r
LEFT JOIN latest_report AS lr
    ON lr.resort_id = r.id AND lr.rn = 1
LEFT JOIN latest_obs AS lo
    ON lo.resort_id = r.id AND lo.rn = 1
LEFT JOIN snow_24h AS s24
    ON s24.resort_id = r.id
WHERE r.active
ORDER BY r.name
"""

# Same as LIST_SQL, plus the detail-only resort columns, for one slug
DETAIL_SQL = """
WITH latest_report AS (
    SELECT
        resort_id, scraped_at, reported_at, status,
        base_depth_cm, new_snow_24h_cm, new_snow_7d_cm,
        runs_open, runs_total, lifts_open, lifts_total,
        ROW_NUMBER() OVER (
            PARTITION BY resort_id
            ORDER BY scraped_at DESC, id DESC
        ) AS rn
    FROM snow_reports
),
latest_obs AS (
    SELECT
        resort_id, valid_at,
        temperature_c, precipitation_mm, snowfall_cm, wind_kmh,
        ROW_NUMBER() OVER (
            PARTITION BY resort_id
            ORDER BY valid_at DESC
        ) AS rn
    FROM weather_observations
    WHERE is_forecast = false
      AND valid_at <= NOW()
)
SELECT
    r.id, r.slug, r.name, r.latitude, r.longitude, r.website_url,
    r.report_url, r.pricing_url, r.hours_text, r.notes,
    lr.scraped_at, lr.reported_at, lr.status,
    lr.base_depth_cm, lr.new_snow_24h_cm, lr.new_snow_7d_cm,
    lr.runs_open, lr.runs_total, lr.lifts_open, lr.lifts_total,
    lo.valid_at AS weather_valid_at,
    lo.temperature_c, lo.precipitation_mm, lo.snowfall_cm, lo.wind_kmh
FROM resorts AS r
LEFT JOIN latest_report AS lr
    ON lr.resort_id = r.id AND lr.rn = 1
LEFT JOIN latest_obs AS lo
    ON lo.resort_id = r.id AND lo.rn = 1
WHERE r.slug = %(slug)s
  AND r.active
"""

# All rows of one forecast run share a fetched_at, so DENSE_RANK() = 1 keeps every
# hour of the newest run. Only one resort, so no PARTITION BY is needed.
FORECAST_SQL = """
WITH ranked_snapshots AS (
    SELECT
        valid_at,
        temperature_c, precipitation_mm, snowfall_cm, wind_kmh,
        DENSE_RANK() OVER (ORDER BY fetched_at DESC) AS snap_rank
    FROM weather_observations
    WHERE is_forecast = true
      AND resort_id = %(resort_id)s
      AND valid_at > NOW()
      AND valid_at <= NOW() + INTERVAL '72 hours'
)
SELECT valid_at, temperature_c, precipitation_mm, snowfall_cm, wind_kmh
FROM ranked_snapshots
WHERE snap_rank = 1
ORDER BY valid_at
"""


def list_resorts(conn) -> list[dict]:
    return conn.execute(LIST_SQL).fetchall()


def get_resort(conn, slug: str) -> dict | None:
    return conn.execute(DETAIL_SQL, {"slug": slug}).fetchone()


def get_forecast(conn, resort_id: int) -> list[dict]:
    return conn.execute(FORECAST_SQL, {"resort_id": resort_id}).fetchall()
