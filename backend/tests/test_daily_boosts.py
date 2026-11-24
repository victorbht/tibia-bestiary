import asyncio

import httpx

from app.services import daily_boosts


def test_boosts_cache_and_partial_outage(monkeypatch):
    daily_boosts._cache.clear()
    calls = []

    async def fetch(path, root):
        calls.append(path)
        if path == "boostablebosses":
            raise httpx.ConnectError("unavailable")
        return {"status": "available", "name": "Dragon", "image_url": None, "updated_at": None}

    monkeypatch.setattr(daily_boosts, "_fetch", fetch)
    result = asyncio.run(daily_boosts.get_daily_boosts())
    assert result["creature"]["name"] == "Dragon"
    assert result["boss"]["status"] == "unavailable"
    assert asyncio.run(daily_boosts.get_daily_boosts()) == result
    assert len(calls) == 2
    daily_boosts._cache.clear()


def test_expired_data_is_not_presented_as_todays_boost(monkeypatch):
    daily_boosts._cache.clear()
    daily_boosts._cache["creatures"] = (0, {"status": "available", "name": "Yesterday"})

    async def fail(path, root):
        raise ValueError("invalid response")

    monkeypatch.setattr(daily_boosts, "_fetch", fail)
    result = asyncio.run(daily_boosts.get_daily_boosts())
    assert result["creature"]["name"] is None
    assert result["creature"]["status"] == "unavailable"
    daily_boosts._cache.clear()


def test_normalizes_v5_response(monkeypatch):
    def handler(request):
        return httpx.Response(200, json={
            "creatures": {"boosted": {"name": "Dragon", "image_url": "https://static.tibia.com/dragon.gif"}},
            "information": {"timestamp": "2026-11-24T10:00:00Z"},
        })

    original = httpx.AsyncClient
    monkeypatch.setattr(daily_boosts.httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    result = asyncio.run(daily_boosts._fetch("creatures", "creatures"))
    assert result["name"] == "Dragon"
    assert result["updated_at"] == "2026-11-24T10:00:00Z"
    assert result["image_url"].startswith("https://static.tibia.com/")
    assert result["animated_image_url"].startswith("https://tibiadata.bytewizards.de/api/v1/assets/")
