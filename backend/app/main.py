from contextlib import asynccontextmanager
import os
from fastapi.staticfiles import StaticFiles

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from app.api import (
    bestiary_router,
    bosstiary_router,
    characters_router,
    creatures_router,
    hunt_planner_router,
    hunts_router,
    paw_fur_router,
)
from app.database import get_session, init_db
import app.models  # noqa: F401 ensures SQLModel tables are registered
from app.services.creature_sync import CreatureSyncError, sync_creatures
from app.api.bazaar import router as bazaar_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Tibia Bestiary Tracker", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/admin/creatures/sync")
def sync_creature_catalog(session: Session = Depends(get_session)):
    try:
        return sync_creatures(session)
    except CreatureSyncError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


app.include_router(characters_router)
app.include_router(creatures_router)
app.include_router(bestiary_router)
app.include_router(hunts_router)
app.include_router(hunt_planner_router)
app.include_router(paw_fur_router)
app.include_router(bosstiary_router)
app.include_router(bazaar_router)

if os.getenv("BESTIARY_FRONTEND_DIR"):
    app.mount("/", StaticFiles(directory=os.environ["BESTIARY_FRONTEND_DIR"], html=True), name="frontend")
