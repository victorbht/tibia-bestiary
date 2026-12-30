from sqlmodel import select
from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import BestiaryProgress, HuntImport, ProgressChange

TEXT = "Killed Monsters:\n 20x dragon\n 60x scarlett etzel\n 3x unknown creature"


def impact(client, text=TEXT, **extra):
    result = client.post("/characters/1/hunt-analyser/impact", headers=headers(), json={"text":text, **extra})
    assert result.status_code == 200, result.text
    return result.json()


def test_preview_is_read_only_and_confirmation_matches_projection(online):
    online.patch("/characters/1/bestiary/1", headers=headers(), json={"kills":990})
    online.patch("/online/characters/1/visibility", headers=headers(), json={"public":True})
    race = online.post("/online/challenges", headers=headers(), json={"title":"Dragon goal", "metric":"valid_kills", "duration_hours":24, "creature_ids":[1], "target_kills":10}).json()["id"]
    online.post(f"/online/challenges/{race}/join", headers=headers(), json={"character_id":1})
    preview = online.post("/characters/1/hunt-analyser/preview", headers=headers(), json={"text": TEXT})
    assert preview.status_code == 200, preview.text
    predicted = preview.json()["impact"]
    assert predicted == impact(online)
    assert (predicted["valid_kills"],predicted["charm_points"],predicted["boss_points"],predicted["completed"]) == (10,25,100,1)
    assert {b["id"] for b in predicted["badges"]} == {"valid_kills_1000","completed_1","bosses_1","boss_points_100","hunts_1"}
    assert predicted["challenges"][0]["added"] == 10
    for session in app.dependency_overrides[get_session]():
        assert session.exec(select(HuntImport)).all() == []
        assert len(session.exec(select(ProgressChange)).all()) == 1
        assert session.exec(select(BestiaryProgress)).one().kills == 990
    result = online.post("/characters/1/hunt-analyser/import", headers=headers(), json={"text":TEXT})
    assert result.status_code == 200, result.text
    actual = result.json()["impact"]
    assert actual == predicted
    assert online.get(f"/online/challenges/{race}", headers=headers()).json()["leaderboard"][0]["score"] == 10
    duplicate = impact(online)
    assert duplicate["duplicate"] is True and duplicate["valid_kills"] == 0 and duplicate["badges"] == []


def test_adjustments_and_account_badges_are_deduplicated(online):
    online.patch("/characters/1/bestiary/1", headers=headers(), json={"kills":990})
    data = impact(online, "Killed Monsters:\n20x dragon", adjustments=[{"creature_id":1,"kills":5}])
    assert data["valid_kills"] == 5 and data["completed"] == 0
    second = online.post("/characters", headers=headers(), json={"name":"Other Alice"}).json()["id"]
    online.patch(f"/characters/{second}/bestiary/1", headers=headers(), json={"kills":1000})
    data = impact(online, "Killed Monsters:\n20x dragon")
    assert {b["id"] for b in data["badges"]} == {"hunts_1"}
    assert online.post("/characters/1/hunt-analyser/impact", headers=headers("bob"), json={"text":TEXT}).status_code == 404
    assert online.post("/characters/1/hunt-analyser/impact", headers=headers(), json={"text":TEXT,"adjustments":[{"name":"absent","kills":2}]}).status_code == 400


def test_accumulated_hunt_only_projects_the_difference(online):
    first = "Session data: From 2026-11-25, 01:00:00 to 2026-11-25, 01:10:00\nKilled Monsters:\n 10x dragon"
    second = "Session data: From 2026-11-25, 01:00:00 to 2026-11-25, 01:20:00\nKilled Monsters:\n 15x dragon"
    assert online.post("/characters/1/hunt-analyser/import", headers=headers(), json={"text":first}).status_code == 200
    predicted = impact(online, second)
    assert predicted["valid_kills"] == 5
    result = online.post("/characters/1/hunt-analyser/import", headers=headers(), json={"text":second})
    assert result.status_code == 200
    assert result.json()["impact"] == predicted


def test_editing_accumulated_hunt_adjusts_only_new_segment(online):
    first = "Session data: From 2026-11-25, 01:00:00 to 2026-11-25, 01:10:00\nKilled Monsters:\n 10x dragon"
    second = "Session data: From 2026-11-25, 01:00:00 to 2026-11-25, 01:20:00\nKilled Monsters:\n 15x dragon"
    online.post("/characters/1/hunt-analyser/import", headers=headers(), json={"text":first})
    edits = [{"creature_id":1,"kills":7}]
    predicted = impact(online, second, adjustments=edits)
    assert predicted["valid_kills"] == 7
    result = online.post("/characters/1/hunt-analyser/import", headers=headers(), json={"text":second,"adjustments":edits})
    assert result.status_code == 200
    assert result.json()["impact"] == predicted
    assert result.json()["imported"][0]["new_kills"] == 17


def test_preview_and_history_reuse_catalog_sprites(online):
    from app.models import Creature, Boss
    for session in app.dependency_overrides[get_session]():
        dragon = session.get(Creature, 1)
        dragon.image_url = "https://example.invalid/dragon.png"
        dragon.bestiary_class = "Dragon"
        boss = session.get(Boss, 1)
        boss.image_url = "https://example.invalid/scarlett.png"
        session.add(dragon)
        session.add(boss)
        session.commit()
    preview = online.post("/characters/1/hunt-analyser/preview", headers=headers(), json={"text": TEXT}).json()
    items = {row["name"]: row for row in preview["items"]}
    assert items["Dragon"]["image_url"] == "https://example.invalid/dragon.png"
    assert items["Dragon"]["bestiary_class"] == "Dragon"
    assert items["Scarlett Etzel"]["image_url"] == "https://example.invalid/scarlett.png"
    saved = online.post("/characters/1/hunt-analyser/import", headers=headers(), json={"text": TEXT})
    assert saved.status_code == 200, saved.text
    history = online.get("/characters/1/hunt-analyser/imports", headers=headers()).json()
    detail = online.get(f"/characters/1/hunt-analyser/imports/{history[0]['id']}", headers=headers()).json()
    assert {row["name"]: row.get("image_url") for row in detail["items"]} == {row["name"]: row.get("image_url") for row in preview["items"]}
