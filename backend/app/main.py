import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app import queries
from app.database import get_conn, pool
from app.models import ResortDetail, ResortListItem


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open()
    yield
    pool.close()


app = FastAPI(title="snowbelt API", lifespan=lifespan)

# Browsers only let a page call an API on another origin if the API allows it (CORS).
# Comma-separated list; the default is Vite's dev server.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in
                   os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",")],
    allow_methods=["GET"],
)


@app.api_route("/health", methods=["GET", "HEAD"])  # some uptime monitors send HEAD
def health():
    return {"status": "ok"}


@app.get("/resorts", response_model=list[ResortListItem])
def list_resorts(conn=Depends(get_conn)):
    """Every active resort with its latest snow report, weather and 24 h snowfall, sorted by name."""
    return [ResortListItem.from_row(row) for row in queries.list_resorts(conn)]


@app.get("/resorts/{slug}", response_model=ResortDetail)
def get_resort(slug: str, conn=Depends(get_conn)):
    """One resort's latest report and weather, plus links, hours and the 72 h forecast."""
    row = queries.get_resort(conn, slug)
    if row is None:
        raise HTTPException(status_code=404,
                            detail=f"No active resort with slug '{slug}'")
    forecast = queries.get_forecast(conn, row["id"])
    return ResortDetail.from_row(row, forecast)
