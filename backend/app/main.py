from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import pool
from app.models import Resort


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open()
    yield
    pool.close()


app = FastAPI(title="Snow App API", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/resorts", response_model=list[Resort])
def list_resorts():
    with pool.connection() as conn:
        rows = conn.execute(
            """
            SELECT slug, name, latitude, longitude, website_url
            FROM resorts
            WHERE active
            ORDER BY name
            """
        ).fetchall()
    return rows