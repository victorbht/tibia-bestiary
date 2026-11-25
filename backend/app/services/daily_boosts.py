"""Daily boosted creatures from TibiaData v5, cached independently per source."""
import asyncio
from datetime import datetime, timezone
from time import monotonic

import httpx
from app.services.sprite_catalog import ANIMATED_SPRITE_ASSETS

BASE_URL = "https://api.tibiadata.com/v5"
_cache: dict[str, tuple[float, dict]] = {}
_checked: dict[str, float] = {}
_pending: dict[str, asyncio.Task] = {}
CACHE_SECONDS = 30
MANUAL_COOLDOWN_SECONDS = 10


async def _fetch(path: str, root: str) -> dict:
    async with httpx.AsyncClient(timeout=6) as client:
        response = await client.get(f"{BASE_URL}/{path}")
        response.raise_for_status()
        payload = response.json()
    boosted = payload[root]["boosted"]
    name = boosted["name"]
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Missing boosted name")
    image = boosted.get("image_url")
    asset = ANIMATED_SPRITE_ASSETS.get(name.casefold())
    return {
        "status": "available",
        "name": name,
        "image_url": image if isinstance(image, str) and image.startswith("https://static.tibia.com/") else None,
        "animated_image_url": f"https://tibiadata.bytewizards.de/api/v1/assets/{asset}" if asset else None,
        "updated_at": payload.get("information", {}).get("timestamp"),
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


async def _refresh(path: str, root: str) -> dict:
    try:
        result = await _fetch(path, root)
        lifetime = CACHE_SECONDS
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        result = {"status": "unavailable", "name": None, "image_url": None, "updated_at": None,
            "checked_at": datetime.now(timezone.utc).isoformat()}
        lifetime = 15
    _checked[path] = monotonic()
    _cache[path] = (monotonic() + lifetime, result)
    return result


async def _cached(path: str, root: str, force: bool = False) -> dict:
    cached = _cache.get(path)
    if cached and cached[0] > monotonic() and (not force or monotonic() - _checked.get(path, 0) < MANUAL_COOLDOWN_SECONDS):
        return cached[1]
    loop = asyncio.get_running_loop()
    pending = _pending.get(path)
    if pending is None or pending.done() or pending.get_loop() is not loop:
        pending = loop.create_task(_refresh(path, root))
        _pending[path] = pending
    try:
        return await asyncio.shield(pending)
    finally:
        if pending.done() and _pending.get(path) is pending:
            _pending.pop(path, None)


async def get_daily_boosts(force: bool = False) -> dict:
    creature, boss = await asyncio.gather(
        _cached("creatures", "creatures", force),
        _cached("boostablebosses", "boostable_bosses", force),
    )
    return {"creature": creature, "boss": boss, "source": "TibiaData", "source_url": "https://tibiadata.com"}
