"""Daily boosted creatures from TibiaData v5, cached independently per source."""
import asyncio
from datetime import datetime, timezone
from time import monotonic

import httpx
from app.services.sprite_catalog import ANIMATED_SPRITE_ASSETS

BASE_URL = "https://api.tibiadata.com/v5"
_cache: dict[str, tuple[float, dict]] = {}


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


async def _cached(path: str, root: str) -> dict:
    cached = _cache.get(path)
    if cached and cached[0] > monotonic():
        return cached[1]
    try:
        result = await _fetch(path, root)
        lifetime = 300
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        # Never present yesterday's cached creature as today's boost.
        result = {"status": "unavailable", "name": None, "image_url": None, "updated_at": None}
        lifetime = 60
    _cache[path] = (monotonic() + lifetime, result)
    return result


async def get_daily_boosts() -> dict:
    creature, boss = await asyncio.gather(
        _cached("creatures", "creatures"),
        _cached("boostablebosses", "boostable_bosses"),
    )
    return {"creature": creature, "boss": boss, "source": "TibiaData", "source_url": "https://tibiadata.com"}
