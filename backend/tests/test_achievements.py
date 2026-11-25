from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import BestiaryProgress, BosstiaryProgress, HuntImport


def get(client, who="alice"):
    response = client.get("/online/achievements", headers=headers(who))
    assert response.status_code == 200, response.text
    return response.json()


def test_achievements_are_private_and_exclude_overkills(online):
    assert online.get("/online/achievements").status_code == 401
    assert get(online)["unlocked"] == 0
    online.patch("/characters/1/bestiary/1", headers=headers(), json={"kills": 5000, "echo_warden_completed": True})
    own = get(online)
    assert own["metrics"] == {"valid_kills": 1000, "completed": 1, "echo": 1, "bosses": 0, "hunts": 0}
    assert own["unlocked"] == 3
    assert get(online, "bob")["unlocked"] == 0
    online.patch("/characters/1/bestiary/1", headers=headers(), json={"kills": 900, "echo_warden_completed": False})
    assert get(online)["unlocked"] == 0


def test_achievements_deduplicate_species_bosses_and_identical_hunts(online):
    second = online.post("/characters", headers=headers(), json={"name":"Other Alice"}).json()["id"]
    for session in app.dependency_overrides[get_session]():
        for char, kills in ((1, 600), (second, 800)):
            session.add(BestiaryProgress(character_id=char, creature_id=1, kills=kills, echo_warden_completed=True))
            session.add(BosstiaryProgress(character_id=char, boss_id=1, kills=100))
            session.add(HuntImport(character_id=char, raw_text="sample", content_hash="same-hunt"))
        session.commit()
    data = get(online)
    assert data["metrics"] == {"valid_kills": 800, "completed": 0, "echo": 1, "bosses": 1, "hunts": 1}
    assert data["total"] == 21
    assert len({item["id"] for item in data["items"]}) == 21
    assert all(0 <= item["percent"] <= 100 for item in data["items"])
    assert all(item["unlocked"] == (item["current"] >= item["target"]) for item in data["items"])
    online.delete(f"/characters/{second}", headers=headers())
    assert get(online)["metrics"]["valid_kills"] == 600
