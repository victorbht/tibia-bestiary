import asyncio

import httpx

from app.services import daily_boosts
from test_online import online, headers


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


def test_manual_refresh_bypasses_cache_with_short_cooldown(monkeypatch):
    daily_boosts._cache.clear(); daily_boosts._checked.clear()
    clock = [100.0]
    calls = []
    monkeypatch.setattr(daily_boosts, "monotonic", lambda: clock[0])
    async def fetch(path, root):
        calls.append(path)
        return {"status":"available", "name":f"Creature {len(calls)}"}
    monkeypatch.setattr(daily_boosts, "_fetch", fetch)
    first = asyncio.run(daily_boosts._cached("creatures", "creatures"))
    clock[0] = 111
    assert asyncio.run(daily_boosts._cached("creatures", "creatures")) == first
    assert asyncio.run(daily_boosts._cached("creatures", "creatures", True))["name"] == "Creature 2"
    asyncio.run(daily_boosts._cached("creatures", "creatures", True))
    assert len(calls) == 2
    clock[0] = 142
    assert asyncio.run(daily_boosts._cached("creatures", "creatures"))["name"] == "Creature 3"
    daily_boosts._cache.clear(); daily_boosts._checked.clear()


def test_simultaneous_requests_share_upstream_fetch(monkeypatch):
    daily_boosts._cache.clear(); daily_boosts._checked.clear()
    calls = []
    async def fetch(path, root):
        calls.append(path)
        await asyncio.sleep(0)
        return {"status":"available", "name":path}
    monkeypatch.setattr(daily_boosts, "_fetch", fetch)
    async def run():
        return await asyncio.gather(*(daily_boosts.get_daily_boosts(True) for _ in range(5)))
    results = asyncio.run(run())
    assert len(calls) == 2
    assert all(result == results[0] for result in results)
    daily_boosts._cache.clear(); daily_boosts._checked.clear()


def test_refresh_query_and_no_browser_cache(online, monkeypatch):
    import importlib
    main = importlib.import_module("app.main")
    calls = []
    async def get(force=False):
        calls.append(force)
        return {"creature":{}, "boss":{}}
    monkeypatch.setattr(main, "get_daily_boosts", get)
    response = online.get("/daily-boosts?refresh=true", headers=headers())
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert calls == [True]
