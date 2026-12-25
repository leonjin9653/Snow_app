# Architecture

*Last updated December 25, 2026. Collection and storage are running; the API serves resorts with their latest data; frontend slice 1 (map, list, panel) runs locally. The real schema lives in `backend/db/schema.sql`. If this page and that file disagree, the file wins.*

## The big picture

The system has three independent parts that only talk to each other through the database:

```
                    ┌───────────────────────────────┐
                    │   1. COLLECTION (scheduled)    │
                    │                                │
  Resort websites ──►  Scraper adapters (1/resort)   │
  Open-Meteo API ───►  Weather fetcher               │
  Webcams (later) ──►  Busyness estimator            │
                    └───────────────┬────────────────┘
                                    │ writes timestamped rows
                                    ▼
                    ┌───────────────────────────────┐
                    │   2. STORAGE                   │
                    │   PostgreSQL                   │
                    │   resorts, snow_reports,       │
                    │   weather, scrape_runs         │
                    └───────────────┬────────────────┘
                                    │ reads
                                    ▼
                    ┌───────────────────────────────┐
                    │   3. SERVING                   │
                    │   Backend API (FastAPI)        │
                    │   GET /resorts,                │
                    │   /resorts/{slug}, /drive-times│
                    └───────────────┬────────────────┘
                                    │ JSON over HTTP
                                    ▼
                    ┌───────────────────────────────┐
                    │   Frontend (React + Leaflet)   │
                    │   map, markers, sidebar        │
                    └───────────────────────────────┘
```

**Why split it this way:** scrapers break often, because resort sites change without warning. If collection is separate from serving, a broken scraper never takes the website down. The site keeps showing the last good data, along with its timestamp.

## 1. Collection

### Scraper adapters

- One adapter per resort, because every site is different.
- Each adapter does two things: **fetch** (get the HTML or JSON) and **parse** (turn it into the common format).
- Every adapter returns the same shape, a `SnowReport` object (see below). Nothing downstream needs to know which resort the data came from.
- The raw response is saved too, so parsers can be fixed and old pages re-parsed. In production, raw pages are kept as GitHub Actions artifacts for 30 days. Longer-term storage is undecided (D13).

```
fetch(resort) -> raw HTML/JSON   ──►   parse(raw) -> SnowReport   ──►   validate   ──►   save
```

### Validation and failure detection

Every scrape is logged in `scrape_runs`, whatever the outcome. A scrape is marked as **failed** or **suspicious** when:

- **Failed:** the request errors or times out, or the parser raises because the page layout changed. For HTTP errors, the error page and the blocking headers are kept as evidence (D15).
- **Suspicious:** the values are implausible, such as a negative depth, more runs open than exist, or a base depth that moved more than 100 cm since the last saved report. The checks and thresholds live in `collectors/validate.py`.

Neither writes a snow report, so bad data never replaces good data. If any resort fails or is suspicious, the script exits non-zero, the GitHub Actions run turns red, and GitHub emails the owner.

**Known gap:** the Moonstone parser returns an empty report instead of raising when the layout changes, so that failure is logged as a success.

### Weather

- Open-Meteo, queried by each resort's latitude and longitude. Free, no API key.
- Decided in D6: an hourly job stores observations, and a job every 6 hours stores a 72-hour forecast snapshot. Each observations run looks back 24 hours to fill gaps left by dropped runs (D15). Re-saving an hour is safe because the insert is an upsert.

### Schedules

| Source | How often | Why |
|---|---|---|
| Snow reports | 3×/day: 7 AM, noon and 4 PM Toronto time (EST) | Resorts update about once or twice a day. Polite scraping. |
| Weather observations | Hourly | Cheap, and the API allows it |
| Weather forecast | Every 6 hours | Keeps forecast history without storing mostly duplicate rows (D6) |
| Webcam busyness (later) | Frequent during operating hours only | See `DECISIONS.md` |

**Scheduler:** GitHub Actions cron (`.github/workflows/`). It's free and doesn't need an always-on server, but it's best-effort and sometimes drops runs. A more reliable trigger will be chosen together with app hosting (D14, D15).

## 2. Storage

PostgreSQL, hosted on Neon (D13). Snow reports and forecast snapshots are kept, never overwritten. Weather observations have one row per resort per hour, refreshed if fetched again. History is the long-term asset.

**Never run `schema.sql` on Neon:** it drops every table. Change the live schema with `ALTER` or `CREATE INDEX`, and update `schema.sql` to match.

```
resorts
  id, slug, name, latitude, longitude, website_url, report_url,
  adapter_name, pricing_url, hours_text, notes, active

snow_reports                -- one row per successful scrape
  id, resort_id, scraped_at, reported_at (resort's own timestamp if given),
  status (open / closed / unknown),
  base_depth_cm, new_snow_24h_cm, new_snow_7d_cm,
  runs_open, runs_total, lifts_open, lifts_total,
  scrape_run_id

weather_observations
  id, resort_id, fetched_at, valid_at,
  temperature_c, precipitation_mm, snowfall_cm, wind_kmh, is_forecast
  -- unique index weather_obs_one_per_hour: one observation per (resort_id, valid_at);
  -- forecast rows are not limited, so each 6-hour snapshot is kept

scrape_runs                 -- one row per attempt, success or failure
  id, resort_id, source, started_at, finished_at,
  status (success / failed / suspicious), error_message, raw_payload_path
```

**Normalization rules:**

- All depths in **cm**, all temperatures in **°C**, all timestamps in **UTC** (converted to Toronto time only for display).
- Store **counts** (`runs_open`, `runs_total`), not percentages. A percentage can always be computed from counts, but not the reverse.
- A field the resort doesn't report is **NULL**, never 0. Zero snow and unknown snow mean different things.

## 3. Serving

### Backend API (FastAPI)

| Endpoint | Returns | Status |
|---|---|---|
| `GET /health` | `{"status": "ok"}` | Built |
| `GET /resorts` | All active resorts, each with `latest_report` and `weather` (the newest past hour), or `null` if there's none yet, plus `snowfall_24h_cm` (the sum of the past 24 hourly observations; `null` with no observations, `0` when none fell); for the map and list | Built |
| `GET /resorts/{slug}` | Everything above, plus links, hours, notes and `forecast` (the newest forecast run's next 72 h); 404 for an unknown or inactive slug | Built |
| `GET /drive-times` | Driving time from the user to every resort (D7) | Week 3 |
| `GET /resorts/{slug}/history` | Time series | After MVP |
| `GET /rankings?lat=&lon=&weights=` | Personalized ranking | After MVP |

### Frontend

- React (built with Vite), with react-leaflet for the map and CARTO Positron tiles (free key in `VITE_CARTO_KEY`, D19). The design system is in D19.
- **Main screen:** designed for the day-tripper (D4). A list of all 12 resorts beside the map leads with open/closed status, runs open, the temperature and new snow. Selecting a resort, on the map or in the list, opens a detail panel with the forecast lower down. The address carries `?resort=slug`.
- **Data flow:** `App.jsx` fetches `/resorts` once, and again on return to the tab if the data is more than 15 min old. The panel fetches `/resorts/{slug}`. Formatting, sorting, staleness and forecast summaries are plain functions in `src/lib/`, tested with Vitest.
- **Distance from the user (D7):** the browser asks for location, and the backend gets driving times from OpenRouteService, so the API key never reaches the browser. If location is denied or the call fails, the frontend shows straight-line km instead.
- Weather overlays (later): radar or precipitation tile layers from a free provider. Check current terms before choosing one.

## Hosting (all free tiers)

| Part | Choice | Note |
|---|---|---|
| Database | Neon (D13) | Running |
| Scheduled jobs | GitHub Actions | Running; a more reliable trigger is planned (D15) |
| Backend | Render (D14) | Not deployed yet. The free tier may sleep when idle, so the first load is slow |
| Frontend | **Open (D14):** Vercel, Netlify or GitHub Pages | Static site |

Check current free-tier terms before committing, because these change often.

## Repo layout

```
/
├── CLAUDE.md
├── docs/            PRODUCT.md, ARCHITECTURE.md, ROADMAP.md, DECISIONS.md, data-audit.md
├── backend/
│   ├── app/         main.py (routes, CORS), queries.py (SQL), models.py (response models), database.py (connection pool)
│   ├── collectors/  adapters/ (one file per resort), weather.py, snow_report.py, db.py, run_*.py, raw_store.py, validate.py, timeutil.py
│   ├── db/          schema.sql, seed.sql
│   └── tests/       parser tests using saved pages, plus validation and runner tests
├── frontend/
│   ├── public/      favicon, loading/ (the snowboarder frames)
│   └── src/         App.jsx, api.js, components/ (ResortMap, SnowLayer, ResortList, ResortPanel, Loading, Sign),
│                    lib/ (format, mapLabels, flakes, hooks, plus *.test.js), styles/ (tokens.css, app.css)
└── .github/workflows/  scheduled scrape and weather jobs, tests on every push
```

**Testing approach:** save a real copy of each resort's report page in `tests/fixtures/` and test the parser against it. Tests never touch live sites. When a site changes its layout, save the new page as a fixture and update the parser against it.
