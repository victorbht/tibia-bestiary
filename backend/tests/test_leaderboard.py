from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import BestiaryProgress, BosstiaryProgress, Character


def get(client, **params):
    response = client.get("/online/leaderboard", headers=headers(), params=params)
    assert response.status_code == 200, response.text
    return response.json()


def seed(client):
    for char, who in ((1, "alice"), (2, "bob")):
        client.patch(f"/online/characters/{char}/visibility", headers=headers(who), json={"public": True})
        client.patch(f"/characters/{char}/bestiary/1", headers=headers(who), json={"kills": 1200, "echo_warden_completed": True})
    client.patch("/characters/1", headers=headers(), json={"world": "Yubra"})
    client.patch("/characters/2", headers=headers("bob"), json={"world": "Antica"})


def test_leaderboard_is_public_only_and_cannot_expose_private_names(online):
    assert online.get("/online/leaderboard").status_code == 401
    assert get(online)["items"] == []
    seed(online)
    private = online.post("/characters", headers=headers("bob"), json={"name":"Secret Bob", "world":"SecretWorld", "guild_public":False}).json()["id"]
    online.patch(f"/characters/{private}/bestiary/1", headers=headers("bob"), json={"kills": 10000})
    data = get(online)
    assert len(data["items"]) == 2
    assert "SecretWorld" not in data["worlds"]
    assert get(online, q="Secret")["items"] == []
    online.patch("/online/characters/2/visibility", headers=headers("bob"), json={"public": False})
    assert [r["name"] for r in get(online)["items"]] == ["Alice Char"]


def test_leaderboard_matches_progress_metrics_and_preserves_ties_when_searching(online):
    seed(online)
    data = get(online)
    assert [(r["rank"], r["score"]) for r in data["items"]] == [(1, 35), (1, 35)]
    assert data["items"][0]["base_charm_points"] == 25
    assert get(online, metric="valid_kills")["items"][0]["score"] == 1000
    assert get(online, metric="echo_wardens")["items"][0]["score"] == 1
    assert get(online, metric="echo_points")["items"][0]["score"] == 10
    assert get(online, metric="completed")["items"][0]["score"] == 1
    online.patch("/characters/2/bestiary/1", headers=headers("bob"), json={"kills": 500, "echo_warden_completed": False})
    assert get(online, q="Bob")["items"][0]["rank"] == 2
    assert get(online, world="antica")["items"][0]["rank"] == 1
    assert get(online, world="Antica")["my_positions"] == []
    assert get(online)["my_positions"][0]["name"] == "Alice Char"


def test_boss_ranking_and_pagination(online):
    seed(online)
    for session in app.dependency_overrides[get_session]():
        session.add(BosstiaryProgress(character_id=1, boss_id=1, kills=60))
        for i in range(30):
            session.add(Character(name=f"Public {i:02}", owner_id="bob-id", guild_public=True))
        session.commit()
    data = get(online, metric="boss_points")
    assert (data["items"][0]["name"], data["items"][0]["score"]) == ("Alice Char", 100)
    assert get(online, metric="bosses_completed")["items"][0]["score"] == 1
    assert data["total"] == 32 and len(data["items"]) == 25
    assert len(get(online, page=2)["items"]) == 7
    assert get(online, page=999)["page"] == 2
    assert len(get(online, page_size=50)["items"]) == 32
    assert online.get("/online/leaderboard?metric=invalid", headers=headers()).status_code == 422
