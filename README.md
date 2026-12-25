# snowbelt

A free web app that shows ski and snowboard conditions for southern Ontario hills on one interactive map, so you can decide where and when to go without checking a dozen resort websites. Coming to [snowbeltski.com](https://snowbeltski.com).

**Status:** in progress. Snow reports from 3 resorts and weather are collected on a schedule, and the API serves the latest conditions and forecasts. The map is next (target: public MVP by January 11, 2027).

## Planned features

- Interactive map of 12 southern Ontario resorts with current conditions and driving times
- Snow depth and open terrain scraped from resort reports, weather from Open-Meteo
- Later: personalized "where should I go today?" ranking, webcam-based lift wait estimates, historical trends

## Tech stack

Python (FastAPI) · PostgreSQL (Neon) · React + Leaflet (JavaScript) · GitHub Actions for scheduled scraping

## Docs

- [Product](docs/PRODUCT.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Decisions](docs/DECISIONS.md)
- [Data audit](docs/data-audit.md)
