# Decisions

Leon makes the design decisions in this project. Each entry records the options, the trade-offs, a recommendation, and the final choice with the reason for it. Being able to explain these choices matters as much as the code.

**Status key:** 🟡 Open · ✅ Decided

---

## Foundations

### D1. Backend language and framework ✅ Python + FastAPI (Oct 29, 2026)

| Option | For | Against |
|---|---|---|
| **Python + FastAPI** | Builds on Leon's Python; same language as the scrapers and future ML; auto-generated API docs | Less "new language" learning on the backend |
| Node + Express (TypeScript) | One language across the whole stack | Learning two new things at once on a deadline |

**Recommendation:** Python + FastAPI. The new-language learning happens in the frontend (JavaScript or TypeScript) and SQL.

**Decision:** Python + FastAPI.
**Why:** Builds on existing Python skills; same language as the scrapers and future ML.

### D2. Frontend ✅ React + Leaflet, JavaScript (Oct 29, 2026)

| Option | For | Against |
|---|---|---|
| **React + Leaflet** | Industry standard; free maps with no key; lots of examples | React has a learning curve |
| Plain HTML/JS + Leaflet | Simpler | Gets messy as the sidebar and ranking grow; less resume value |
| Mapbox instead of Leaflet | Nicer-looking maps | Needs an API key; usage limits |

Also decide: **JavaScript or TypeScript?** TypeScript catches mistakes earlier and is valued by employers, but adds setup.

**Decision:** React + Leaflet, written in JavaScript.
**Why:** Industry standard with lots of examples; free maps with no API key. JavaScript over TypeScript to keep the learning curve manageable on the November deadline; TypeScript can be adopted later.

### D3. Database ✅ PostgreSQL from day one (Oct 29, 2026)

| Option | For | Against |
|---|---|---|
| **PostgreSQL from day one** | What you'll deploy anyway; strong time-series querying; resume value | Slightly more setup |
| SQLite first, move later | Zero setup | You'll do a migration mid-project |

**Recommendation:** Postgres from the start. Hosted Postgres free tiers make SQLite's setup advantage small.

**Decision:** PostgreSQL from day one.
**Why:** It's what gets deployed anyway, and it avoids a mid-project migration.

### D4. Who does the main screen serve first? ✅ Day-tripper (Dec 24, 2026)

- **Day-tripper ("where today?")**: current conditions and distance first
- **Planner ("next weekend")**: forecasts and trends first

**Decision:** Day-tripper. Markers and popups lead with open/closed status, runs open, new snow, current weather and distance. The 72 h forecast goes lower, in the resort detail view.
**Why:** It matches the data we actually collect: current reports and weather. The planner view needs weeks of history for trends, and the forecast only reaches 3 days.

---

## Data collection

### D5. Hours and pricing ✅ Manual entry each season (Oct 29, 2026)

Scraping these is fragile, and they rarely change. **Recommendation:** enter them manually each season in the resort seed file, and always link to the resort's own pricing page.

**Decision:** Enter manually each season in the resort seed file, with a link to the resort's pricing page.
**Why:** Rarely changes and is formatted differently on every site, so scraping it would be fragile code for little benefit.

### D6. Store forecasts, or fetch them live? ✅ Hybrid: store both (Nov 13, 2026)

Storing forecasts lets you later measure how accurate forecasts were (a good analysis project). Fetching live is simpler.

**Decision:** The decision is to have a hybrid approach. An hourly job stores the last 3 hours (raised to 24 hours on Dec 24, see D15). A job every 6 hours stores a 72-hour snapshot.
**Why:** The site reads only from the DB so it fits the free tier for Postgres and it keeps forecast history so forecast accuracy can be measured later. The alternative being storing everything hourly would be like 1GB per year with a LOT of that just being duplicates of the same rows.

### D11. SnowReport implementation ✅ Pydantic, lax mode (Nov 12, 2026)

| Option | For | Against |
|---|---|---|
| **Pydantic BaseModel** | Same library FastAPI uses; checks types when a report is created; rejects timestamps without a timezone | Extra dependency |
| Dataclass | Built in, nothing to install | Type hints aren't enforced |

**Decision:** Pydantic in lax mode (converts "45" to 45). All sanity checks live in `validate.py`, none in the model.
**Why:** BeautifulSoup scrapes data always gets wrapped with quotations so text comes out like "20". Lax mode auto converts that text into an integer 20. Strict mode would reject "20" and force every adapter to have its own int() calls to convert strings to integers.  Also having all sanity checks in validate.py is more straight forward and declutters the code.

### D18. Validation and parsing rules after the QA pass ✅ (Dec 25, 2026)

A full test pass on Dec 25 found three rules that needed a choice:

| Question | Decision | Why |
|---|---|---|
| The depth-jump check compares against the last saved report, but suspicious reports aren't saved. A real jump (0 → 120 cm on opening day) would stay "suspicious" forever. | **Compare only against a report saved in the last 48 h** (`DEPTH_JUMP_WINDOW`). | A stale pre-season 0 isn't a fair baseline. At worst, a real jump is held back for 48 h, then accepted. |
| A resort posting tomorrow's date in the evening gives a `reported_at` after `scraped_at`. | **Allow up to 1 day** (`REPORTED_AT_SLACK`). | It's normal behaviour, not bad data. |
| An optional field the parser can't read (e.g. a misspelled date). | **It becomes `None`; the scrape still succeeds**, the same in every adapter. | One unreadable optional field shouldn't throw away the rest of a good report. Missing *required* parts of the page (the runs and lifts tables) still raise, because that means the layout changed. |


---

## Distance

### D7. Distance: straight-line or driving time? ✅ Driving time via OpenRouteService (Dec 24, 2026)

Straight-line distance is free and instant. Driving time needs a routing service (free options exist, with rate limits), and roads like Highway 400 vs. back roads make a real difference.

| Routing option | For | Against |
|---|---|---|
| **OpenRouteService** | Free API key; OpenStreetMap data; one matrix call covers user → every resort | No live traffic; daily free limits |
| Mapbox Matrix | Polished; some traffic data | Card on file; terms limit storing results |
| Public OSRM demo | No key | Usage policy forbids production use |

**Decision:** Driving time from OpenRouteService's matrix API, built in Week 3. The backend makes the call (the API key stays in an env var and never reaches the browser), one request per visit, with rounded and cached coordinates. If the user denies location or the call fails, show straight-line km computed in the browser instead.
**Why:** Driving time is what a day-tripper actually decides on (D4), and the roads between the GTA and the hills make straight-line distance misleading. ORS is free with no card, and the straight-line fallback keeps distance working when it's down.

---

## Needed by Phase 8 (busyness)

### D8. How to measure lift wait times ✅ Track individuals in short clips (Oct 29, 2026)

**Decision:** Once an hour during operating hours, record a 2–5 minute clip from a webcam that shows a lift line. Detect and track the last ~5 people in line and measure how long they take to reach the chair. Show the average as a wait-time estimate.

**Why:** Tracking specific people through a crowd on a low-resolution, outdoor camera (snow, glare, occlusion, similar-looking riders) is a hard, real multi-object tracking problem. Solving it with measured accuracy is a strong ML project, and Leon chose it deliberately as the challenge.

**Design problems to solve in Phase 8:**

- **Clip length vs. wait length.** If the wait is longer than the clip, the tracked people won't reach the chair before the clip ends. Plan: measure how fast tracked people *advance* during the clip (position in line per minute), then estimate the full wait as line length ÷ advance rate. Direct timing works only when the wait is shorter than the clip.
- **Needs true video.** Still images refreshed every minute can't support tracking. The data audit must record which cameras are real live streams.
- **Don't build from scratch.** Start from a pretrained person detector (e.g. YOLO) and an existing multi-object tracker (e.g. ByteTrack or DeepSORT). The original work is defining each camera's lift-line region, reducing ID switches and lost tracks, fine-tuning on labeled frames from these cameras, and turning tracks into a wait time.
- **Ground truth is what makes it impressive.** Hand-time real people in recorded clips and report the estimate's error (e.g. "mean absolute error of X minutes over N clips"). A measured accuracy number is the evidence the model works.
- **Fallback.** If tracking is unreliable on a given camera, fall back to counting + Little's Law (option B below) for that camera, so the site always shows something.

**Options considered:**

| Option | How it works | Difficulty |
|---|---|---|
| A. Track individuals (original) | Continuous video, person re-identification across frames | Very hard; needs a live stream, not still images |
| **B. Count + Little's Law** | Count people in line in one frame. Wait ≈ people in line ÷ lift throughput (seats per chair × chairs per minute) | Moderate; works with still images |
| C. Short video bursts | Every N minutes, sample the stream for ~1–2 min and measure how fast the line moves | Moderate–hard; needs a live stream |
| D. Busyness index only | Count people and compare to that camera's usual count ("busier than a typical Saturday") | Easiest |

A is the chosen approach, run on short clips as in C; B and D are fallbacks.

### D10. Blue Mountain's JSON feed ✅ Use the feed directly for now (Oct 29, 2026)

Blue Mountain's report is loaded from a third-party JSON feed (MTNPowder) using an access token embedded in its public page. The feed is the richest data source of all 12 resorts, but it isn't a published public API. See `data-audit.md`.

| Option | For | Against |
|---|---|---|
| Use the feed directly | Clean, structured, cm + inches, many fields | Not an offered API; the token can change; terms unclear |
| Render the page in a headless browser and read the visible numbers | Uses only what any visitor sees | Heavier (Playwright), slower, more fragile |
| Ask Blue Mountain for permission | Removes the doubt | May take time or get no reply |

**Decision:** Use the feed directly while the project is small. If the project grows (real traffic, or anything beyond a personal/portfolio project), ask Blue Mountain for permission or switch to reading the rendered page.
**Why:** It's by far the cleanest and richest data source, and the project is non-commercial and low-volume for now.

**Ground rules:**

- Don't hard-code or commit the token. Read it from Blue Mountain's page at scrape time (it's in the page's own request), so a token change doesn't break the scraper and no credential lives in the repo.
- Keep the request rate the same as every other resort (a few times a day).
- Keep this logic inside the Blue Mountain adapter only, so swapping to another approach later touches one file.
- Revisit this decision if the site's terms say otherwise, or if Blue Mountain asks.

### D9. Webcam terms of use 🟡

Check each resort's terms before processing its feeds. Never store or publish identifiable images of people. Only publish counts.

---

## Planning

### D12. MVP deadline ✅ Moved to Jan 11, 2027 (Dec 21, 2026)

**Decision:** The public MVP target moves from Nov 30, 2026 to January 11, 2027.
**Why:** The Nov 30 target was missed. Three weeks over winter break leaves room for the remaining phases (validation, two more adapters, the full API, the frontend and deployment) before the new term starts.

### D16. Name ✅ snowbelt, at snowbeltski.com (Dec 24, 2026)

"Snow App" was a placeholder.

| Option | For | Against |
|---|---|---|
| **snowbeltski.com** | Short, has "snow" in it, names the region that gets the lake-effect snow; the .com looked unregistered on Dec 24 | snowbelt.com itself is taken |
| Snow Seekers | Flows well | SnowSeekers.ca already publishes snow conditions for BC and Alberta |

**Decision:** snowbelt, with the domain snowbeltski.com.
**Why:** Short, catchy, has "snow" in it, and a matching .com looked available.
**Timing:** rename the code and repo right before starting the frontend. Until then, keep using "Snow App". The Neon database name can stay `snow_app`, since users never see it and changing it would break `DATABASE_URL`.
**Done (Dec 25, 2026):** the code, docs and User-Agents say snowbelt. Still `snow_app`, on purpose: the database name, the local folder and (for now) the GitHub repo.

### D17. MVP resort coverage ✅ All 12 resorts (Dec 24, 2026)

**Decision:** The MVP map shows all 12 target resorts, not only the ones with a working scraper.
**What this means:** the other 9 resorts need rows in `seed.sql`, which also gets them weather, since the weather jobs run for every active resort. A resort without an adapter shows its weather and "not reported yet" for snow. Adapters for the other 9 can come after the MVP.

---

## Frontend

### D19. Frontend design ✅ Trail-sign look, map plus list, desktop first (Dec 25, 2026)

Decided in a grilling session on Dec 25 (questions Q1–Q37). The main choices:

| Area | Decision |
|---|---|
| Scope | Design the whole MVP frontend now, and build it in slices. Slice 1 (Week 2) is the map, the list, the detail panel and the loading screen |
| Device | **Desktop first.** Slice 1 stacks on a phone (map above the list). The real phone layout, a bottom sheet, comes in Week 3 |
| Layout | Map plus a list of all 12 resorts: open first, then A–Z (by drive time once D7 lands). Selecting a resort swaps the list for a detail panel, and the address shows `?resort=slug` so links can be shared |
| Look | **Trail signs.** Solid-colour plates with white condensed text and a thin white keyline, used only for map markers, the wordmark and status. Everything else is flat |
| Colour | Snowpack `#FAFCFE`, Glacier `#DCEBF7`, Signpost blue `#1F5FA8` (links, selection, focus; never a status), Open green `#1E7A46`, Lift-hut charcoal `#2B3138` (closed). "No report" is a white sign with a charcoal outline |
| Type | Barlow Condensed for names and numbers, Barlow for body text, self-hosted (`@fontsource`), in sentence case. Barlow was drawn from highway signage |
| Wordmark | Lowercase **snowbelt** |
| Map | react-leaflet, with CARTO Positron tiles. Since Sept 2026 they need a free key (`VITE_CARTO_KEY`), which covers 5M requests a month for non-commercial use. The key is public by design, so restrict it to our domain in CARTO's dashboard |
| Liveliness | Falling snow around resorts where our latest Open-Meteo hour has snowfall (3 intensities). It is still for reduced-motion users. A radar overlay comes later, with the map-overlays add-on |
| Freshness | "7:40 am, 3 h ago" in Toronto time. A report goes stale after 36 h: its numbers fade and the source line says so |
| Forecast | 3 day summaries (snow, high and low temperature, peak wind), worked out in the browser |
| Loading | A snowboarder loop: two frames, toe edge and heel edge (art by Leon). Full-screen on the first visit; after 4 s it says the server is waking up (Render's free tier sleeps). A small version shows between pages |
| CSS and tests | Plain CSS with variables (`src/styles/tokens.css`), no Tailwind. Vitest for the plain functions in `src/lib/` |

**Resort pages (Week 3):** `/resorts/<slug>`, pre-rendered at build time with their own title and description, plus a `sitemap.xml`, so search engines can find each resort. They hold the hourly forecast, full hours and prices, getting there, and links to the report, trail map and webcams. The panel stays the quick view and links to the page. Trail maps are linked, not embedded, because they are the resorts' artwork.

**After the MVP:** a powder-day badge from a fixed forecast rule (no notifications, since that would need accounts), and special events kept by hand like D5.

**Why:** The day-tripper (D4) needs to scan all 12 resorts at once, so a list sits beside the map. Signs are the vernacular of a ski hill and stay legible in glare. White and light blue alone is the stock "winter app" look, so the sign motif and the real-data snow carry the identity.

---

## Hosting

### D13. Hosted database ✅ Neon (Dec 22, 2026)

| Option | For | Against |
|---|---|---|
| **Neon** | 1 GB free per project; scales to zero when idle but never pauses; plain Postgres | No file storage |
| Supabase | Storage buckets (could hold raw pages); one service for more features | 500 MB free; pauses after a week of low activity; many features we don't use |

Estimated growth: ~100–150 MB/year of snow reports and weather. Raw pages (~3 GB/year uncompressed) don't belong in the database either way.

**Decision:** Neon, free plan.
**Why:** Twice the free storage, no pausing, and it's just Postgres, which is all the app uses. Raw pages stay as 30-day GitHub Actions artifacts for now; long-term storage for them is a separate, later decision.

### D14. App hosting 🟡 Backend: Render (Dec 24, 2026); frontend host and scheduler still open

- **Backend ✅ Render**, chosen over Railway. If the free tier sleeps when idle, the first load will be slow.
- **Frontend 🟡** Vercel, Netlify or GitHub Pages. Needed in Week 3.
- **Scheduler 🟡** a more reliable trigger than GitHub cron (D15). Needed in Week 3.

Check current free-tier terms before choosing.

### D15. Collection reliability ✅ Backfill now, better scheduler with D14 (Dec 24, 2026)

A diagnosis on Dec 24 found three problems:
- **GitHub cron is best-effort.** Hourly weather ran only 9 times in about 45 hours, and two daily 12:00 scrapes were dropped. Because each run only looked back 3 hours, the gaps were permanent.
- **Snow Valley returned 403** to one GitHub runner, while the same request worked from a home connection. The site is behind Cloudflare bot protection, so the likely cause is the data-centre IP. The error page wasn't kept, so this wasn't confirmed.
- **Failures were invisible.** A failed resort still left the workflow run green.

**Decision:**
- The observations job looks back 24 hours. The insert is an upsert, so re-saving hours is safe.
- On an HTTP error, keep the error page as the raw payload, plus the `server`, `cf-ray` and `cf-mitigated` headers in `error_message`. Watch the next runs.
- The scrape and weather scripts exit non-zero when any resort is `failed` or `suspicious`, so the run turns red and GitHub emails the owner.
- In Week 3, together with D14, move scheduling to an external trigger (e.g. cron-job.org calling `workflow_dispatch`) or the app host's own cron.
- If Snow Valley keeps returning 403: run its fetch from a non-data-centre IP, or ask Snow Valley to allowlist the scraper. **Never** disguise the scraper as a browser to get past bot protection.

**Why:** The backfill stops the data loss today for a one-line change. Keeping the evidence is needed before choosing a Snow Valley fix. A red run is the cheapest possible alert. A proper scheduler belongs with the hosting decision, not before it.
