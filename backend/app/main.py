from app.api.stamina import router as stamina_router
from contextlib import asynccontextmanager
import os
from fastapi.staticfiles import StaticFiles

from fastapi import Depends, FastAPI, HTTPException, Response, status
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
from app.services.online_auth import authorize, online_enabled
from app.api.online import router as online_router
from app.api.challenges import router as challenges_router
from app.api.achievements import router as achievements_router
from app.api.leaderboard import router as leaderboard_router
from app.services.daily_boosts import get_daily_boosts
from app.api.progress_history import router as progress_history_router
from app.api.evolution import router as evolution_router
from app.api.hunt_objectives import router as hunt_objectives_router
from app.api.quest_access import router as quest_access_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    if online_enabled() and not all(os.getenv(key) for key in ("SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY", "BESTIARY_ADMIN_EMAILS")):
        raise RuntimeError("Configure Supabase e os administradores antes de ativar o modo online")
    if online_enabled() and os.getenv("RENDER") and not os.getenv("BESTIARY_DATABASE_URL", "").startswith(("postgres://", "postgresql://", "postgresql+psycopg://")):
        raise RuntimeError("No Render, o modo online exige PostgreSQL persistente. Configure BESTIARY_DATABASE_URL.")
    init_db()
    if online_enabled():
        from pathlib import Path
        import json
        from sqlmodel import select
        from app.models import Boss, Creature
        from app.database import engine
        catalog = json.loads((Path(__file__).resolve().parents[1] / "catalog.json").read_text(encoding="utf-8"))
        with Session(engine) as session:
            for key, model in (("creatures", Creature), ("bosses", Boss)):
                names = {row.name for row in session.exec(select(model))}
                for row in catalog[key]:
                    if row["name"] not in names:
                        session.add(model(**row))
            from app.services.rattica_reference import apply_catalog
            apply_catalog(session)
            session.commit()
    if online_enabled() and get_session not in app.dependency_overrides:
        from app.services.community_market import backfill_shared_quotes
        from app.database import engine
        with Session(engine) as session:
            backfill_shared_quotes(session)
            session.commit()
    push_task = None
    if online_enabled() and get_session not in app.dependency_overrides:
        import asyncio
        from app.services.stamina_push import configure_scheduler,delivery_worker
        from app.database import engine
        await asyncio.to_thread(configure_scheduler,engine)
        push_task=asyncio.create_task(delivery_worker(engine))
    task = None
    if online_enabled() and get_session not in app.dependency_overrides:
        import asyncio
        from app.services.account_deletion import deletion_worker
        from app.database import engine
        task = asyncio.create_task(deletion_worker(engine))
    try:
        yield
    finally:
        if push_task:
            import asyncio
            push_task.cancel()
            try:await push_task
            except asyncio.CancelledError:pass
        if task:
            import asyncio
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass


app = FastAPI(title="Tibia Tracker", version="0.1.0", lifespan=lifespan, dependencies=[Depends(authorize)])

app.include_router(stamina_router)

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


@app.middleware("http")
async def revalidate_frontend_entry(request, call_next):
    response = await call_next(request)
    if request.url.path in ("/", "/index.html") and response.headers.get("content-type", "").startswith("text/html"):
        response.headers["Cache-Control"] = "no-cache"
    if request.url.path in ("/sw.js", "/manifest.webmanifest", "/offline.html"):
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/daily-rashid")
def rashid_today(response: Response):
    from app.services.daily_rashid import daily_rashid
    response.headers["Cache-Control"] = "no-store"
    return daily_rashid()


@app.get("/daily-boosts")
async def daily_boosts(response: Response, refresh: bool = False):
    response.headers["Cache-Control"] = "no-store"
    return await get_daily_boosts(force=refresh)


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
app.include_router(online_router)
app.include_router(challenges_router)
app.include_router(achievements_router)
app.include_router(leaderboard_router)
app.include_router(progress_history_router)
app.include_router(evolution_router)
app.include_router(hunt_objectives_router)
app.include_router(quest_access_router)
from app.api.items import router as items_router
from app.services.worlds import router as worlds_router
app.include_router(worlds_router)
app.include_router(items_router)
from app.api.market import router as market_router
app.include_router(market_router)
from app.api.market_captures import router as market_captures_router
app.include_router(market_captures_router)
from app.api.system_market import router as system_market_router
app.include_router(system_market_router)
from app.api.world_board import router as world_board_router
app.include_router(world_board_router)
from app.api.world_map import router as world_map_router, personal_router as personal_map_router
app.include_router(world_map_router)
app.include_router(personal_map_router)

from app.api.planning import router as planning_router
app.include_router(planning_router)

from app.api.live_monitor import router as live_monitor_router
app.include_router(live_monitor_router)

from app.api.collector_monitor import router as collector_monitor_router
app.include_router(collector_monitor_router)
from app.api.market_availability import router as market_availability_router
app.include_router(market_availability_router)

from app.api.market_quality import router as market_quality_router
app.include_router(market_quality_router)

from app.api.onboarding import router as onboarding_router
app.include_router(onboarding_router)

if os.getenv("BESTIARY_FRONTEND_DIR"):
    app.mount("/", StaticFiles(directory=os.environ["BESTIARY_FRONTEND_DIR"], html=True), name="frontend")
