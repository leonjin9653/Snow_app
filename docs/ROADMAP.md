# Roadmap

*Last updated: December 25, 2026. The original target (Nov 30, 2026) was missed. New target: a deployed public MVP by **January 11, 2027** (see D12 in `DECISIONS.md`).*

## Guiding rules

- Build one thin slice that works end to end before going wide: one resort, scraped → stored → served → shown on the map.
- Ship something deployed and public early. A live link on a resume beats a polished local project.
- Each phase ends with something that works.
- Midterms and coursework come first. Each week has a "minimum" so a bad week doesn't derail the plan.

---

## Phase 0: Foundations (~~Oct 29 – Nov 4~~, minimum done)

- [x] Make the foundation decisions in `DECISIONS.md` (D1–D4)
- [x] Create the GitHub repo, add these docs, set up the folder structure
- [x] Data audit for all 12 resorts, off-season pass (`docs/data-audit.md`). In-season re-check still to do, see its checklist.
- [ ] Build the resort seed file: name, coordinates, URLs, hours, pricing link (3 of 12 in `backend/db/seed.sql`; no hours yet)
- [x] Open-Meteo script: fetch weather with Python (`collectors/weather.py`, runs for every active resort)

**Minimum:** repo exists, audit done for the 3 resorts you'll scrape first.

## Who does what

**Leon** writes the API SQL queries, any schema changes and the ranking. He also saves in-season fixture pages, checks seed data, creates accounts and secrets, and writes the resume bullet. **Claude** builds `validate.py`, raw payload saving, adapters, workflows, the FastAPI glue, the React frontend, tests and the README draft, one reviewable change at a time. **Leon decides** the rest of D14 (frontend host and scheduler), which extra adapters to add, and the validation thresholds.

**Cut order if behind:** stretch adapters → mobile polish → driving times (keep straight-line distance). Never cut scheduled collection.

## Week 1: Collection running in production (Dec 22 – Dec 28)

Hills are open, so scheduled collection moves up from the last phase to this week.

- [x] Postgres schema written by hand; `SnowReport` format; `scrape_runs` logging; weather fetcher writing to the DB
- [x] Cleanups: `.env.example`, stale `readme` line in `backend/pyproject.toml`
- [x] Save raw payloads and set `scrape_runs.raw_payload_path`
- [x] Validation (`collectors/validate.py`, marks runs `suspicious` and skips the insert)
- [x] Save December fixtures for Moonstone, Horseshoe and Snow Valley (all closed that day; the open-day tests edit a closed page)
- [x] Horseshoe and Snow Valley adapters (3 of 3); `run_scrape.py` loops over adapters with a delay
- [x] Seed rows for Horseshoe and Snow Valley, with pricing URLs
- [x] D13: hosted DB, decided: Neon
- [x] Hosted DB set up on Neon; GitHub Actions cron: scrape 3×/day, weather hourly, forecast every 6 h

**Exit:** 3 resorts scraping on a schedule into the hosted DB; tests green.

## Week 2: API and frontend start (Dec 29 – Jan 4)

- [x] FastAPI app with `GET /resorts` (resort info only)
- [x] Collection fixes (D15): 24 h weather backfill, keep the error page on HTTP errors, red workflow runs on any failure
- [x] Leon: SQL for the latest report, latest observation and current forecast per resort, plus the detail query (final fixes by Claude, in `app/queries.py`); `snow_reports (resort_id, scraped_at DESC)` index
- [x] `GET /resorts` returns joined data (latest report and weather); `GET /resorts/{slug}` adds the forecast; 404 for unknown slugs; CORS
- [x] D4 (main screen user): day-tripper. D7 (distance): driving time via OpenRouteService, straight-line fallback
- [x] Moonstone parser: raise an error when the page layout changes (it used to return an empty report, logged as a success)
- [x] QA pass over the whole codebase, and its fixes (D18): wrong "Opening soon" status, decimal snow amounts, 0/0 on missing tables, per-resort transactions, 48 h depth baseline, count limits, inactive resorts skipped
- [ ] Save real open-day pages as fixtures once each of the 3 resorts opens, and check the parsers against them
- [x] Seed rows for the other 9 resorts, so all 12 show on the map with weather (D17). Claude drafts them; Leon checks the coordinates and runs them on Neon
- [x] Rename Snow App to snowbelt (D16), right before starting the frontend
- [x] Frontend design plan (D19)
- [x] Frontend slice 1: Vite + React + Leaflet; sign markers, resort list, detail panel, falling snow, loading screen (placeholder art)
- [ ] Leon: `snowfall_24h_cm` in the list query (branch `api-snowfall-24h`); Claude adds it to the model and tests
- [ ] Leon: free CARTO keys (one for localhost, one restricted to snowbeltski.com) in `frontend/.env.local`; the two snowboarder PNGs in `frontend/public/loading/`
- [ ] Stretch: Glen Eden and Dagmar adapters

**Exit:** both endpoints return real joined data; the map shows markers locally.

## Week 3: Finish, deploy, ship (Jan 5 – Jan 11)

- [x] Sidebar with conditions, weather, "last updated" and closed / no-report states (in slice 1, D19)
- [ ] Distance from the user: browser geolocation, then a backend `GET /drive-times` calling the OpenRouteService matrix API (`ORS_API_KEY` in env), with straight-line km as the fallback (D7). Then sort the list by drive time
- [ ] Mobile-friendly layout: the bottom sheet over the map (D19)
- [ ] Resort pages at `/resorts/<slug>`: React Router, pre-rendered at build time, `sitemap.xml` (D19). Claude compares the pre-render tools first; Leon picks where the build gets the resort facts
- [ ] Polish pass (Impeccable): pick extras such as a hillshade, a selected-sign lift or a wordmark swing
- [ ] Check CARTO's basemap terms and restrict the production key before deploy
- [ ] D14: backend is Render. Still to choose: the frontend host (Vercel, Netlify or GitHub Pages) and a scheduler more reliable than GitHub cron (an external `workflow_dispatch` trigger or the host's cron, D15)
- [ ] Deploy backend and frontend at snowbeltski.com; then add the URL to the User-Agents in `collectors/identity.py`
- [ ] Snow Valley: if the 403s continue, decide between a non-data-centre IP and asking them to allowlist us (D15)
- [ ] Failure alert: failed runs already turn red (D15). Add a daily check that alerts if a job hasn't run at all in 24 h
- [ ] README with screenshots, architecture diagram and live link
- [ ] Resume bullet
- [ ] Stretch: Blue Mountain (D10 rules), Lakeridge, Brimacombe

**Exit:** public URL live with all 12 resorts on the map, scheduled jobs running, README done. **This is the January deliverable.**

---

## After the MVP (in-season)

Hills are opening now, so Phase 5 overlaps the MVP work above: in-season pages may break parsers while the API and frontend are still being built.

| When | Phase | Notes |
|---|---|---|
| December – January (hills open) | **Phase 5: Fix and collect** | Scrapers will hit real in-season pages for the first time. Expect fixes. Keep data flowing every day. |
| January | **Phase 6: Ranking v1** | Design it once you've seen real data. Deterministic, explainable, user-adjustable weights. |
| January – February | **Phase 7: Map overlays** | Temperature and precipitation layers; a radar layer (e.g. RainViewer, check its terms) |
| After MVP | **Powder days and events** | A powder-day badge from a fixed forecast rule; special events as hand-kept rows (D19) |
| February | **Phase 8: Busyness estimation** | Webcam computer vision. Start with 1–2 cameras that clearly show a lift line. |
| Late season | **Phase 9: History and trends** | Charts from collected data |
| Next season | **Phase 10: Predictions** | Needs a full season of history |
| Only if traffic | **Phase 11: Community** | Accounts, photos, reviews, moderation |

## Resume milestones

- **Jan 11:** "Built and deployed a full-stack web app (Python/FastAPI, PostgreSQL, React) aggregating live conditions for 12 Ontario ski resorts via scheduled scrapers and a weather API." (Adjust to what's actually true.)
- **Later:** add the ranking algorithm, the computer vision busyness estimates, and real usage numbers.
