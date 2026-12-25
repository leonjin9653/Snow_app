# CLAUDE.md

## Project

snowbelt (snowbeltski.com, see D16) is a free public web app showing ski and snowboard conditions for southern Ontario resorts on an interactive map. Built for day-trippers asking "where should I go today?" Scheduled GitHub Actions jobs scrape resort snow reports and fetch Open-Meteo weather into Postgres (Neon). FastAPI serves the data to a React + Leaflet frontend.

**Deadline:** public MVP by January 11, 2027.

## Docs: read what the task needs

- `docs/ROADMAP.md`: current week, priorities, who does what. Check this first for any new feature.
- `docs/DECISIONS.md`: decisions and reasons. Check before proposing a library, service or design change.
- `docs/ARCHITECTURE.md`: system design and data flow. If it disagrees with the code, `backend/db/schema.sql` or `DECISIONS.md`, those win. Point out the mismatch.
- `docs/PRODUCT.md`: audience, principles, non-goals. Read for UI and feature work.
- `docs/data-audit.md`: what each resort's site offers. Read before writing or fixing an adapter.

## Working with Leon

Leon is a first-year University of Waterloo student. He's comfortable with Python, pandas and OOP, and still learning SQL, web development, JavaScript and deployment. He needs to understand this project well enough to explain it in interviews.

- **Leon makes the design decisions.** Before adding a library or service, or changing the schema or data flow, briefly explain the options and trade-offs, recommend one, and ask.
- **Record decisions** in `docs/DECISIONS.md` with the reason, and tick off finished items in `docs/ROADMAP.md`.
- **Leon writes these himself:** the API's SQL queries, schema changes, and the ranking algorithm. Give hints, review his code and help debug. Don't write them unless he asks.
- **Claude builds the rest:** adapters, validation, workflows, FastAPI glue, frontend, tests.
- **One feature or fix at a time**, small enough for Leon to read and understand.
- **Explain new concepts** (a React hook, CORS, a SQL join) in a few plain sentences in your reply, not in code comments.

## Data safety

- **Never run `backend/db/schema.sql` against Neon.** It drops every table, and the collected history can't be recreated. Change the live schema with `ALTER` or `CREATE INDEX` statements, and update `schema.sql` to match.
- The collectors write to whichever database `DATABASE_URL` points to. Confirm which one that is before running them locally.
- A failed or suspicious scrape never writes a snow report. Log every attempt in `scrape_runs`.
- Secrets go in environment variables, never in code, commits or the frontend.

## Engineering rules

- Python: use `uv`, not `pip`. Frontend: JavaScript, not TypeScript, built with Vite.
- One adapter per resort in `backend/collectors/adapters/`, exposing `SLUG`, `fetch()` and `parse()`. Register it in `ADAPTERS` in `run_scrape.py` and add its row to `db/seed.sql`.
- `parse()` returns a `SnowReport`. It must raise an error when the page layout isn't what it expects, never return an empty report. (Known gap: `moonstone.py` doesn't do this yet, see the roadmap.)
- Units: cm, °C, km/h. Store timestamps in UTC and convert to Toronto time only for display.
- Missing values are `None`/`NULL`, never 0. The UI shows them as "not reported".
- Always show users the source and when the data was last updated.
- Scrape politely: a few requests a day per resort, a descriptive User-Agent, respect `robots.txt`. Never disguise the scraper as a browser to get past bot protection.
- Tests never touch live sites. Parser tests use saved pages in `backend/tests/fixtures/`.
- Scoring and ranking use deterministic code. ML is only for webcam perception.

## Commands

Run from `backend/`. First-time setup: copy `.env.example` to `.env` and fill in `DATABASE_URL`.

| Task | Command |
|---|---|
| Install dependencies | `uv sync` |
| Run tests | `uv run pytest` |
| Run the API | `uv run fastapi dev app/main.py`, then open http://127.0.0.1:8000/docs |
| Check the DB connection | `uv run python test_db.py` |
| Scrape all resorts, or only some | `uv run python -m collectors.run_scrape [horseshoe snow-valley]` |
| Fetch weather | `uv run python -m collectors.run_weather observations` (or `forecast`) |
| Set up an **empty local** database | Run `db/schema.sql`, then `db/seed.sql`, in pgAdmin |

Run collectors with `-m`, or their imports break.

Frontend: run from `frontend/`. First-time setup: copy `.env.example` to `.env.local` and fill in `VITE_CARTO_KEY`.

| Task | Command |
|---|---|
| Install dependencies | `npm install` |
| Run the site (needs the API running, with `CORS_ORIGINS` allowing http://localhost:5173) | `npm run dev`, then open http://localhost:5173 |
| Run tests | `npm test` |
| Lint | `npm run lint` |
| Production build | `npm run build` |

## Before calling a task done

1. Run `uv run pytest` and report the result. A parser or validation change needs a test.
2. For API changes, call the endpoint and check the real response.
3. For UI changes, check it in the browser at phone and desktop widths.
4. Say what you couldn't verify.
