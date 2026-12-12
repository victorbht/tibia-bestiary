from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine, select
from sqlmodel.pool import StaticPool

from app.database import get_session
from app.main import app
from app.models import BestiaryProgress, Boss, Character, Creature, HuntImport
from app.services import bosstiary_service


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def override_get_session() -> Generator[Session, None, None]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as test_client:
        with Session(engine) as session:
            session.add(Character(id=1, name="Tester", world="Antica"))
            session.add(
                Creature(
                    id=1,
                    name="Dragon Lord",
                    bestiary_class="Dragon",
                    difficulty="Medium",
                    kills_required=1000,
                    charm_points=25,
                )
            )
            session.add(
                Creature(
                    id=2,
                    name="Werehyaena",
                    bestiary_class="Lycanthrope",
                    difficulty="Hard",
                    kills_required=2500,
                    charm_points=50,
                )
            )
            session.add(
                Creature(
                    id=3,
                    name="Dragon",
                    bestiary_class="Dragon",
                    difficulty="Medium",
                    kills_required=1000,
                    charm_points=25,
                )
            )
            session.add(
                Boss(
                    id=1,
                    name="Scarlett Etzel",
                    category="Archfoe",
                    stage_1_kills=5,
                    stage_2_kills=20,
                    stage_3_kills=60,
                    stage_1_points=10,
                    stage_2_points=30,
                    stage_3_points=60,
                    image_url="https://static.tibia.com/images/library/scarlettetzel.gif",
                )
            )
            session.add(
                Boss(
                    id=2,
                    name="Zugurosh",
                    category="Bane",
                    stage_1_kills=25,
                    stage_2_kills=100,
                    stage_3_kills=300,
                    stage_1_points=5,
                    stage_2_points=15,
                    stage_3_points=30,
                )
            )
            session.commit()
        yield test_client
    app.dependency_overrides.clear()


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_character_can_store_level_and_vocation(client: TestClient) -> None:
    created = client.post(
        "/characters",
        json={"name": "Planner", "world": "Yubra", "level": 91, "vocation": "Elite Knight"},
    )
    assert created.status_code == 200
    payload = created.json()
    assert payload["level"] == 91
    assert payload["vocation"] == "Elite Knight"

    updated = client.patch(
        f"/characters/{payload['id']}",
        json={"level": 120, "vocation": "Royal Paladin"},
    )
    assert updated.status_code == 200
    assert updated.json()["level"] == 120
    assert updated.json()["vocation"] == "Royal Paladin"


def test_manual_update_is_absolute_and_allows_above_threshold(client: TestClient) -> None:
    response = client.patch("/characters/1/bestiary/1", json={"kills": 1200})
    assert response.status_code == 200
    assert response.json()["new_kills"] == 1200

    response = client.patch("/characters/1/bestiary/1", json={"kills": 900})
    assert response.status_code == 200
    assert response.json()["previous_kills"] == 1200
    assert response.json()["new_kills"] == 900


def test_manual_update_rejects_negative_kills(client: TestClient) -> None:
    response = client.patch("/characters/1/bestiary/1", json={"kills": -1})
    assert response.status_code == 422


def test_bosstiary_manual_progress_and_dashboard(client: TestClient) -> None:
    response = client.patch("/characters/1/bosstiary/1", json={"kills": 21})
    assert response.status_code == 200
    assert response.json()["new_kills"] == 21

    bosstiary = client.get("/characters/1/bosstiary")
    assert bosstiary.status_code == 200
    scarlett = [row for row in bosstiary.json()["items"] if row["name"] == "Scarlett Etzel"][0]
    assert scarlett["category"] == "Archfoe"
    assert scarlett["current_stage"] == 2
    assert scarlett["boss_points_earned"] == 40
    assert scarlett["remaining_kills"] == 39
    assert scarlett["completed"] is False

    dashboard = client.get("/characters/1/bosstiary/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["summary"]["boss_points_earned"] == 40
    assert dashboard.json()["summary"]["in_progress"] == 1


def test_bosstiary_sync_imports_all_categories_and_corrects_existing_bosses(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        bosstiary_service,
        "fetch_bosstiary_catalog",
        lambda: [
            {"name": "Scarlett Etzel", "category": "Nemesis", "image_url": "https://example.com/scarlett.gif"},
            {"name": "New Bane", "category": "Bane", "image_url": None},
            {"name": "New Archfoe", "category": "Archfoe", "image_url": None},
        ],
    )

    response = client.post("/admin/bosses/sync")
    assert response.status_code == 200
    assert response.json()["categories"] == {"Bane": 1, "Archfoe": 1, "Nemesis": 1}
    assert response.json()["created"] == 2
    assert response.json()["updated"] == 1

    bosses = {boss["name"]: boss for boss in client.get("/bosses").json()}
    assert bosses["Scarlett Etzel"]["category"] == "Nemesis"
    assert bosses["Scarlett Etzel"]["stage_3_kills"] == 5
    assert bosses["New Bane"]["stage_3_kills"] == 300
    assert bosses["New Archfoe"]["stage_3_kills"] == 60


def test_character_management_blocks_duplicates_and_preserves_other_characters(client: TestClient) -> None:
    created = client.post("/characters", json={"name": "  New   Knight  ", "world": "Antica"})
    assert created.status_code == 200
    character_id = created.json()["id"]
    path = f"/characters/{character_id}"
    assert client.post("/characters", json={"name": "new knight"}).status_code == 409
    assert client.patch(path, json={"name": " tester "}).status_code == 409
    updated = client.patch(path, json={"name": "New Paladin", "world": None})
    assert updated.status_code == 200
    assert updated.json()["world"] is None
    for owner in (1, character_id):
        assert client.post(f"/characters/{owner}/hunt-analyser/import", json={
            "text": "Killed Monsters:\n  5x dragon lord\n  1x scarlett etzel",
        }).status_code == 200
    assert client.delete(path).status_code == 200
    assert client.get(path).status_code == 404
    assert len(client.get("/characters/1/hunt-analyser/imports").json()) == 1
    from app.models import BestiaryUpdate, BosstiaryProgress, PawFurProgress
    with next(app.dependency_overrides[get_session]()) as session:
        for model in (BestiaryProgress, BestiaryUpdate, BosstiaryProgress, HuntImport, PawFurProgress):
            assert session.exec(select(model).where(model.character_id == character_id)).first() is None


def test_hunt_analyser_preview_reports_unmatched_creatures(client: TestClient) -> None:
    client.patch("/characters/1/bestiary/1", json={"kills": 995})
    response = client.post(
        "/characters/1/hunt-analyser/preview",
        json={"text": "Killed Monsters:\n  10x dragon lord\n  5x unknown thing"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["items"][0]["matched"] is True
    assert payload["items"][0]["significant_kills"] == 5
    assert payload["summary"]["significant_kills"] == 5
    assert payload["items"][1]["name"] == "unknown thing"
    assert payload["items"][1]["kills"] == 5
    assert payload["items"][1]["matched"] is False


def test_bazaar_comparison_caps_kills_and_does_not_assume_missing_entries(client: TestClient) -> None:
    client.patch("/characters/1/bestiary/1", json={"kills": 1200})
    html = '''<div class="AuctionCharacterName">Bazaar Tester</div>
    <div id="BestiaryProgress"><table class="TableContent">
    <tr><td>4</td><td>1,500 x</td><td>Dragon Lord</td><td>Mastery</td><td>Echo Warden</td></tr>
    <tr><td>2</td><td>50</td><td>Dragon</td></tr>
    <tr><td>1</td><td>1</td><td>Unknown Monster</td></tr>
    </table></div>'''
    payload = {"url": "https://www.tibia.com/charactertrade/?auctionid=2273583", "html": html}
    response = client.post("/characters/1/bazaar/compare", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["mine"] == 1000
    assert data["theirs"] == 1050
    assert data["unmapped"] == 1
    assert {row["name"] for row in data["rows"]} == {"Dragon Lord", "Dragon"}
    assert client.get("/characters/1/bestiary").status_code == 200
    payload["url"] = "https://example.com/?auctionid=2273583"
    assert client.post("/characters/1/bazaar/compare", json=payload).status_code == 400


@pytest.mark.parametrize("failure", ["blocked", "unavailable", "timeout", "connection", "verification_page"])
def test_bazaar_unreachable_offers_html_and_saved_page_still_compares(client: TestClient, monkeypatch, failure: str) -> None:
    from urllib.error import HTTPError, URLError
    import app.api.bazaar as bazaar

    def unavailable(*args, **kwargs):
        if failure == "verification_page":
            from io import BytesIO
            return BytesIO(b"<html><title>Verify your browser</title></html>")
        if failure in ("blocked", "unavailable"):
            raise HTTPError("https://www.tibia.com", 403 if failure == "blocked" else 503, "unavailable", {}, None)
        if failure == "timeout":
            raise TimeoutError()
        raise URLError("connection unavailable")

    monkeypatch.setattr(bazaar, "urlopen", unavailable)
    payload = {"url": "https://www.tibia.com/charactertrade/?auctionid=2273583"}
    response = client.post("/characters/1/bazaar/compare", json=payload)
    assert response.status_code == 424
    assert "importe" in response.json()["detail"]

    payload["html"] = '''<link rel="canonical" href="https://www.tibia.com/charactertrade/?auctionid=2273583">
    <div id="BestiaryProgress"><table><tr><td>3</td><td>1,500</td><td>Dragon Lord</td>
    <td><img src="icon_yes.png"></td><td><img src="icon_no.png"></td></tr></table></div>'''
    compared = client.post("/characters/1/bazaar/compare", json=payload)
    assert compared.status_code == 200
    assert compared.json()["theirs"] == 1000
    assert compared.json()["rows"][0]["their_mastery"] is True
    assert compared.json()["rows"][0]["their_echo"] is False


def test_bazaar_rejects_saved_page_from_different_auction(client: TestClient) -> None:
    response = client.post("/characters/1/bazaar/compare", json={
        "url": "https://www.tibia.com/charactertrade/?auctionid=123",
        "html": '<link rel="canonical" href="https://www.tibia.com/charactertrade/?auctionid=456"><div id="BestiaryProgress"></div>',
    })
    assert response.status_code == 422
    assert "outro leilão" in response.json()["detail"]


def test_piercing_bolt_sprite_works_without_primary_catalogue(client: TestClient, monkeypatch) -> None:
    from app.services import hunt_service

    def unexpected_fetch(*args, **kwargs):
        raise AssertionError("Known fallback must not query the missing primary item")

    monkeypatch.setattr(hunt_service, "urlopen", unexpected_fetch)
    hunt_service.resolve_item_sprite_url.cache_clear()
    response = client.get("/characters/1/hunt-analyser/item-sprites/a%20piercing%20bolt", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "https://media.tibia.gg/client/images/items/7363.png"


def test_weekly_targets_are_persistent_separate_and_include_completed_bestiaries(client: TestClient) -> None:
    client.patch("/characters/1/bestiary/1", json={"kills": 1500})
    saved = client.put("/characters/1/hunt-planner/weekly/targets", json={"creature_ids": [1, 3, 1]})
    assert saved.status_code == 200 and saved.json()["creature_ids"] == [1, 3]
    data = client.get("/characters/1/hunt-planner/weekly").json()
    assert data["selected_ids"] == [1, 3]
    assert data["summary"]["selected"] == 2
    assert any(s["weekly_targets_count"] == 2 for s in data["spots"])
    assert any(c["creature_id"] == 1 and c["is_weekly_target"] and c["completed"]
               for s in data["spots"] for c in s["creatures"])
    assert client.get("/characters/1/hunt-objectives/ids").json()["creature_ids"] == []
    other = client.post("/characters", json={"name": "Other Weekly Char"}).json()["id"]
    assert client.get(f"/characters/{other}/hunt-planner/weekly").json()["selected_ids"] == []
    assert client.put("/characters/1/hunt-planner/weekly/targets", json={"creature_ids": [99999]}).status_code == 422
    assert client.get("/characters/1/hunt-planner/weekly").json()["selected_ids"] == [1, 3]
    assert client.put("/characters/1/hunt-planner/weekly/targets", json={"creature_ids": []}).status_code == 200
    assert client.get("/characters/1/hunt-planner/weekly").json()["spots"] == []
    client.put(f"/characters/{other}/hunt-planner/weekly/targets", json={"creature_ids": [1]})
    assert client.delete(f"/characters/{other}").status_code == 200


def test_weekly_ranking_filters_and_missing_spots(client: TestClient, monkeypatch) -> None:
    from app.services import hunt_planner
    from app.services.hunt_planner import HuntSpot, SpotCreature

    def spot(slug, names, level="50+", tags=(), confidence="alta"):
        return HuntSpot(slug, slug, "Test location", level, "Test access", tags, confidence, "Verified test fixture",
                        tuple(SpotCreature(name, "alta") for name in names))
    monkeypatch.setattr(hunt_planner, "HUNT_SPOTS", (
        spot("combo", ["Dragon", "Dragon Lord"]),
        spot("single", ["Dragon Lord"]),
        spot("high", ["Dragon", "Dragon Lord"], "200+ em equipe", ("team",)),
        spot("mage", ["Dragon", "Dragon Lord"], "80+", ("mage",)),
        spot("unverified", ["Werehyaena"], confidence="baixa"),
    ))
    sessions = app.dependency_overrides[get_session]()
    session = next(sessions)
    try:
        character = session.get(Character, 1)
        character.level = 100
        character.vocation = "Elite Knight"
        session.add(character)
        session.commit()
    finally:
        sessions.close()
    client.put("/characters/1/hunt-planner/weekly/targets", json={"creature_ids": [1, 2, 3]})
    data = client.get("/characters/1/hunt-planner/weekly").json()
    assert data["summary"]["without_spots"] == 1
    assert len(data["spots"]) == 4 and data["spots"][-1]["slug"] == "single"
    assert data["spots"][0]["slug"] == "combo"
    filtered = client.get("/characters/1/hunt-planner/weekly?within_level=true&vocation_only=true").json()
    assert {s["slug"] for s in filtered["spots"]} == {"combo", "single"}
    assert filtered["summary"]["available_spots"] == 4
    assert filtered["summary"]["filtered_spots"] == 2
    assert filtered["summary"]["without_spots"] == 1
    assert all(c["is_weekly_target"] for s in filtered["spots"] for c in s["creatures"])


def test_weekly_plan_rejects_missing_character_and_excess_targets(client: TestClient) -> None:
    assert client.get("/characters/999/hunt-planner/weekly").status_code == 404
    assert client.put("/characters/999/hunt-planner/weekly/targets", json={"creature_ids": [1]}).status_code == 404
    assert client.put("/characters/1/hunt-planner/weekly/targets", json={"creature_ids": list(range(31))}).status_code == 422


def test_hunt_analyser_import_is_incremental_and_duplicate_protected(client: TestClient) -> None:
    client.patch("/characters/1/bestiary/1", json={"kills": 900})
    text = "Killed Monsters:\n  50x dragon lord"

    response = client.post("/characters/1/hunt-analyser/import", json={"text": text})
    assert response.status_code == 200
    assert response.json()["imported"][0]["new_kills"] == 950

    response = client.post("/characters/1/hunt-analyser/import", json={"text": text})
    assert response.status_code == 409


def test_hunt_boss_preview_import_edit_and_rollback(client: TestClient) -> None:
    text = "Killed Monsters:\n  1x scarlett etzel\n  10x dragon lord"
    preview = client.post("/characters/1/hunt-analyser/preview", json={"text": text}).json()
    boss = preview["items"][0]
    assert boss["matched"] is True
    assert boss["boss_id"] == 1
    assert boss["catalog"] == "bosstiary"
    assert preview["summary"]["significant_kills"] == 10
    result = client.post("/characters/1/hunt-analyser/import", json={
        "text": text, "adjustments": [{"name": "Scarlett Etzel", "kills": 2}],
    })
    assert result.status_code == 200
    assert result.json()["imported"][0]["new_kills"] == 2
    from app.models import BosstiaryProgress
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.exec(select(BosstiaryProgress)).first().kills == 2
    hunt_id = client.get("/characters/1/hunt-analyser/imports").json()[0]["id"]
    edited = client.patch(f"/characters/1/hunt-analyser/imports/{hunt_id}/items", json={
        "name": "Scarlett Etzel", "kills": 3,
    })
    assert edited.status_code == 200
    assert edited.json()["progress"]["new_kills"] == 3
    assert client.delete(f"/characters/1/hunt-analyser/imports/{hunt_id}/rollback").status_code == 200
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.exec(select(BosstiaryProgress)).first().kills == 0


def test_hunt_analyser_imports_only_difference_when_previous_session_was_not_reset(client: TestClient) -> None:
    first = """Session data: From 2026-09-01, 10:00:00 to 2026-09-01, 10:30:00
Session: 00:30h
Killed Monsters:
  10x dragon lord
Looted Items:
  5x a gold coin
"""
    accumulated = """Session data: From 2026-09-01, 10:00:00 to 2026-09-01, 11:00:00
Session: 01:00h
Killed Monsters:
  18x dragon lord
  2x dragon
Looted Items:
  7x a gold coin
  1x meat
"""

    first_import = client.post("/characters/1/hunt-analyser/import", json={"text": first})
    assert first_import.status_code == 200

    preview = client.post("/characters/1/hunt-analyser/preview", json={"text": accumulated})
    assert preview.status_code == 200
    preview_payload = preview.json()
    assert preview_payload["differential"]["detected"] is True
    assert preview_payload["differential"]["previous_import_id"] == 1
    assert preview_payload["summary"]["duration_seconds"] == 1800
    assert preview_payload["summary"]["total_kills"] == 10
    assert [(item["name"], item["amount"]) for item in preview_payload["loot_items"]] == [
        ("a gold coin", 2),
        ("meat", 1),
    ]
    assert [(item["name"], item["added_kills"]) for item in preview_payload["items"]] == [
        ("Dragon Lord", 8),
        ("Dragon", 2),
    ]

    second_import = client.post("/characters/1/hunt-analyser/import", json={"text": accumulated})
    assert second_import.status_code == 200
    assert [(item["name"], item["added_kills"]) for item in second_import.json()["imported"]] == [
        ("Dragon Lord", 8),
        ("Dragon", 2),
    ]

    bestiary = client.get("/characters/1/bestiary").json()
    rows = {row["name"]: row for row in bestiary["items"]}
    assert rows["Dragon Lord"]["kills"] == 18
    assert rows["Dragon"]["kills"] == 2

    detail = client.get("/characters/1/hunt-analyser/imports").json()[0]
    assert detail["summary"]["total_kills"] == 10


def test_loot_item_tracker_aggregates_hunts_and_rates(client: TestClient) -> None:
    first = """Session data: From 2026-09-01, 10:00:00 to 2026-09-01, 10:30:00
Session: 00:30h
Killed Monsters:
  10x dragon lord
Looted Items:
  100x a gold coin
  2x meat
"""
    second = """Session data: From 2026-09-02, 10:00:00 to 2026-09-02, 11:00:00
Session: 01:00h
Killed Monsters:
  12x dragon
Looted Items:
  200x a gold coin
  1x a small diamond
"""
    assert client.post("/characters/1/hunt-analyser/import", json={"text": first}).status_code == 200
    assert client.post("/characters/1/hunt-analyser/import", json={"text": second}).status_code == 200

    response = client.get("/characters/1/hunt-analyser/loot-items")
    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"] == {
        "total_hunts": 2,
        "hunts_with_loot": 2,
        "tracked_item_types": 3,
        "relevant_item_types": 0,
        "total_item_quantity": 303,
        "total_duration_seconds": 5400,
        "estimated_npc_value": 0,
        "estimated_market_value": 0,
        "market_priced_item_types": 0,
        "priced_item_types": 0,
        "npc_sale_only_item_types": 0,
        "npc_sale_only_value": 0,
    }
    gold = next(item for item in payload["items"] if item["name"] == "a gold coin")
    assert gold["total_amount"] == 300
    assert gold["hunt_count"] == 2
    assert gold["amount_per_hour"] == 200
    assert gold["average_per_hunt"] == 150
    assert gold["max_amount_in_hunt"] == 200
    assert gold["is_relevant"] is False
    assert gold["relevance"] == []


def test_loot_item_tracker_marks_relevant_items(client: TestClient) -> None:
    text = """Session: 01:00h
Looted Items:
  25x a rope belt
  3x a centipede leg
"""
    assert client.post("/characters/1/hunt-analyser/import", json={"text": text}).status_code == 200

    payload = client.get("/characters/1/hunt-analyser/loot-items").json()
    rope_belt = next(item for item in payload["items"] if item["name"] == "a rope belt")
    centipede_leg = next(item for item in payload["items"] if item["name"] == "a centipede leg")
    assert rope_belt["relevance"][0]["detail"] == "Void"
    assert centipede_leg["relevance"][0]["key"] == "weekly_task"
    assert payload["summary"]["relevant_item_types"] == 2


def test_loot_item_tracker_calculates_best_npc_sale_value(client: TestClient) -> None:
    from app.models import ItemNpcValue

    with next(app.dependency_overrides[get_session]()) as session:
        session.add(
            ItemNpcValue(
                item_name="plate armor",
                display_name="Plate Armor",
                npc_value=400,
                buyers_json='["Sam", "Yanni"]',
                source_url="https://example.test/plate-armor",
                npc_sale_only=False,
            )
        )
        session.commit()

    text = """Session: 01:00h
Looted Items:
  3x a plate armor
"""
    assert client.post("/characters/1/hunt-analyser/import", json={"text": text}).status_code == 200

    payload = client.get("/characters/1/hunt-analyser/loot-items").json()
    item = next(item for item in payload["items"] if item["name"] == "a plate armor")
    assert item["unit_npc_value"] == 400
    assert item["total_npc_value"] == 1200
    assert item["npc_buyers"] == ["Sam", "Yanni"]
    assert payload["summary"]["estimated_npc_value"] == 1200
    assert payload["summary"]["priced_item_types"] == 1
    assert payload["summary"]["npc_sale_only_item_types"] == 0


def test_item_market_marks_only_unused_creature_products_for_npc_sale() -> None:
    from app.services.item_market import _is_npc_sale_only

    assert _is_npc_sale_only("troll green", "Creature Products", "", ["Yasir"]) is True
    assert _is_npc_sale_only("rope belt", "Creature Products", "Needed for an imbuement.", ["Yasir"]) is False
    assert _is_npc_sale_only("plate armor", "Armors", "", ["Sam"]) is False


def test_item_market_keeps_only_best_buyers_and_removes_qualifiers() -> None:
    from app.services.item_market import _best_buyers

    assert _best_buyers("Grizzly Adams;Huntsman rank, Yasir, H.L.: 10", 50) == ["Grizzly Adams", "Yasir"]


def test_hunt_preview_marks_relevant_loot_items(client: TestClient) -> None:
    text = """Session: 01:00h
Looted Items:
  25x a rope belt
  3x a centipede leg
  100x a gold coin
"""
    response = client.post("/characters/1/hunt-analyser/preview", json={"text": text})
    assert response.status_code == 200

    items = {item["name"]: item for item in response.json()["loot_items"]}
    assert items["a rope belt"]["relevance"][0]["detail"] == "Void"
    assert items["a centipede leg"]["relevance"][0]["key"] == "weekly_task"
    assert items["a gold coin"]["is_relevant"] is False


def test_hunt_collected_gold_counts_coins_in_preview_and_history(client: TestClient) -> None:
    text = "Looted Items:\n  46x a gold coin\n  3x a platinum coin\n  2x a crystal coin\n  4x meat"
    preview = client.post("/characters/1/hunt-analyser/preview", json={"text": text})
    assert preview.json()["summary"]["collected_gold"] == 20346
    assert client.post("/characters/1/hunt-analyser/import", json={"text": text}).status_code == 200
    history = client.get("/characters/1/hunt-analyser/imports").json()
    assert history[0]["summary"]["collected_gold"] == 20346
    detail = client.get(f"/characters/1/hunt-analyser/imports/{history[0]['id']}").json()
    assert detail["summary"]["collected_gold"] == 20346


def test_history_significant_kills_remain_historical(client: TestClient) -> None:
    client.patch("/characters/1/bestiary/1", json={"kills": 995})
    client.post("/characters/1/hunt-analyser/import", json={"text": "Killed Monsters:\n  12x dragon lord"})
    client.post("/characters/1/hunt-analyser/import", json={"text": "Killed Monsters:\n  20x dragon lord"})
    hunts = client.get("/characters/1/hunt-analyser/imports").json()
    assert hunts[0]["summary"]["significant_kills"] == 0
    assert hunts[1]["summary"]["significant_kills"] == 5
    detail = client.get(f"/characters/1/hunt-analyser/imports/{hunts[1]['id']}").json()
    assert detail["summary"]["significant_kills"] == 5

def test_hunt_analyser_import_accepts_preview_adjustments(client: TestClient) -> None:
    text = "Killed Monsters:\n  10x dragon lord"

    response = client.post(
        "/characters/1/hunt-analyser/import",
        json={"text": text, "adjustments": [{"creature_id": 1, "name": "Dragon Lord", "kills": 12}]},
    )
    assert response.status_code == 200
    assert response.json()["imported"][0]["added_kills"] == 12
    assert response.json()["imported"][0]["new_kills"] == 12

    history = client.get("/characters/1/hunt-analyser/imports").json()
    detail = client.get(f"/characters/1/hunt-analyser/imports/{history[0]['id']}").json()
    assert detail["items"][0]["added_kills"] == 12


def test_hunt_analyser_accepts_html_space_format_and_keeps_history(client: TestClient) -> None:
    text = """Session data: From 2026-08-23, 02:14:02 to 2026-08-23, 02:58:04
Session: 00:44h
Raw XP Gain: 63,326
XP Gain: 94,482
Loot: 42,502
Supplies: 29,653
Balance: 12,849
Killed Monsters:
&#x20; 6x dragon lord
&#x20; 2x unknown thing
Looted Items:
&#x20; 1x a gold coin
"""

    preview = client.post("/characters/1/hunt-analyser/preview", json={"text": text})
    assert preview.status_code == 200
    preview_payload = preview.json()
    assert preview_payload["summary"]["session"] == "00:44h"
    assert preview_payload["summary"]["raw_xp_gain"] == 63326
    assert preview_payload["summary"]["duration_seconds"] == 2642
    assert preview_payload["summary"]["total_kills"] == 8
    assert preview_payload["summary"]["kills_per_hour"] == 11
    assert preview_payload["summary"]["looted_item_types"] == 1
    assert preview_payload["summary"]["looted_item_quantity"] == 1
    assert [(item["name"], item["amount"]) for item in preview_payload["loot_items"]] == [("a gold coin", 1)]
    assert preview_payload["items"][0]["matched"] is True
    assert preview_payload["items"][0]["added_kills"] == 6
    assert preview_payload["items"][0]["kills_per_hour"] == 8
    assert preview_payload["items"][1]["name"] == "unknown thing"
    assert preview_payload["items"][1]["kills"] == 2
    assert preview_payload["items"][1]["matched"] is False
    assert preview_payload["items"][1]["kills_per_hour"] == 3

    imported = client.post("/characters/1/hunt-analyser/import", json={"text": text})
    assert imported.status_code == 200

    history = client.get("/characters/1/hunt-analyser/imports")
    assert history.status_code == 200
    history_payload = history.json()
    assert len(history_payload) == 1
    assert history_payload[0]["summary"]["matched_creatures"] == 1
    assert history_payload[0]["summary"]["unmatched_creatures"] == 1
    assert history_payload[0]["summary"]["duration_seconds"] == 2642
    assert history_payload[0]["summary"]["kills_per_hour"] == 11
    assert history_payload[0]["summary"]["looted_item_types"] == 1
    assert history_payload[0]["summary"]["looted_item_quantity"] == 1
    assert [(item["name"], item["amount"]) for item in history_payload[0]["loot_items"]] == [("a gold coin", 1)]

    detail = client.get(f"/characters/1/hunt-analyser/imports/{history_payload[0]['id']}")
    assert detail.status_code == 200
    detail_payload = detail.json()
    assert "raw_text" in detail_payload
    assert [(item["name"], item["amount"]) for item in detail_payload["loot_items"]] == [("a gold coin", 1)]
    with next(app.dependency_overrides[get_session]()) as session:
        hunt_import = session.exec(select(HuntImport)).first()
        assert hunt_import is not None
        assert hunt_import.loot_items_json == '[{"name":"a gold coin","amount":1}]'
        assert hunt_import.duration_seconds == 2642


def test_hunt_analyser_accepts_json_export(client: TestClient) -> None:
    payload = {
        "Balance": "12,849",
        "Killed Monsters": [
            {"Name": "dragon lord", "Kills": "6"},
            "2x werehyaena",
            {"monster": "unknown thing", "count": "3"},
        ],
        "Looted Items": [
            {"Name": "a gold coin", "Amount": "46"},
            "1x a frosty ear of a troll",
            {"item": "meat", "quantity": 4},
        ],
        "Loot": "42,502",
        "Raw XP Gain": "63,326",
        "Session end": "2026-08-23, 02:58:04",
        "Session length": "00:44h",
        "Session start": "2026-08-23, 02:14:02",
        "Supplies": "29,653",
        "XP Gain": "94,482",
    }

    response = client.post("/characters/1/hunt-analyser/preview", json={"text": __import__("json").dumps(payload)})
    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["session"] == "00:44h"
    assert body["summary"]["session_data"] == "From 2026-08-23, 02:14:02 to 2026-08-23, 02:58:04"
    assert body["summary"]["duration_seconds"] == 2642
    assert body["summary"]["total_kills"] == 11
    assert body["summary"]["kills_per_hour"] == 15
    assert body["summary"]["matched_creatures"] == 2
    assert body["summary"]["unmatched_creatures"] == 1
    assert body["summary"]["looted_item_types"] == 3
    assert body["summary"]["looted_item_quantity"] == 51
    assert [(item["name"], item["amount"]) for item in body["loot_items"]] == [
        ("a gold coin", 46),
        ("a frosty ear of a troll", 1),
        ("meat", 4),
    ]
    assert body["items"][0]["added_kills"] == 6
    assert body["items"][1]["added_kills"] == 2


def test_hunt_analyser_accepts_empty_json_export(client: TestClient) -> None:
    payload = {
        "Balance": "0",
        "Killed Monsters": [],
        "Loot": "0",
        "Looted Items": [],
        "Raw XP Gain": "0",
        "Session end": "2026-08-23, 18:33:16",
        "Session length": "00:00h",
        "Session start": "2026-08-23, 18:33:09",
        "Supplies": "0",
        "XP Gain": "0",
    }

    response = client.post("/characters/1/hunt-analyser/preview", json={"text": __import__("json").dumps(payload)})
    assert response.status_code == 200
    body = response.json()
    assert body["items"] == []
    assert body["summary"]["total_kills"] == 0
    assert body["summary"]["session"] == "00:00h"


def test_hunt_analyser_import_can_be_rolled_back(client: TestClient) -> None:
    text = "Killed Monsters:\n  50x dragon lord"
    client.post("/characters/1/hunt-analyser/import", json={"text": text})

    history = client.get("/characters/1/hunt-analyser/imports").json()
    import_id = history[0]["id"]

    rollback = client.delete(f"/characters/1/hunt-analyser/imports/{import_id}/rollback")
    assert rollback.status_code == 200
    assert rollback.json()["rolled_back"][0]["new_kills"] == 0

    history_after = client.get("/characters/1/hunt-analyser/imports")
    assert history_after.status_code == 200
    assert history_after.json() == []


def test_hunt_analyser_import_item_can_be_edited(client: TestClient) -> None:
    text = "Killed Monsters:\n  50x dragon lord"
    client.post("/characters/1/hunt-analyser/import", json={"text": text})
    import_id = client.get("/characters/1/hunt-analyser/imports").json()[0]["id"]

    response = client.patch(
        f"/characters/1/hunt-analyser/imports/{import_id}/items",
        json={"creature_id": 1, "kills": 35},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["updated"]["old_hunt_kills"] == 50
    assert payload["updated"]["new_hunt_kills"] == 35
    assert payload["progress"]["new_kills"] == 35

    detail = client.get(f"/characters/1/hunt-analyser/imports/{import_id}").json()
    assert detail["items"][0]["added_kills"] == 35

    bestiary = client.get("/characters/1/bestiary").json()
    dragon_lord = [row for row in bestiary["items"] if row["name"] == "Dragon Lord"][0]
    assert dragon_lord["kills"] == 35


def test_hunt_analyser_json_import_item_can_be_edited_by_name(client: TestClient) -> None:
    payload = {"Killed Monsters": [{"Name": "dragon lord", "Kills": "6"}], "Balance": "0"}
    client.post("/characters/1/hunt-analyser/import", json={"text": __import__("json").dumps(payload)})
    import_id = client.get("/characters/1/hunt-analyser/imports").json()[0]["id"]

    response = client.patch(
        f"/characters/1/hunt-analyser/imports/{import_id}/items",
        json={"name": "dragon lord", "kills": 9},
    )
    assert response.status_code == 200
    assert response.json()["progress"]["new_kills"] == 9

    detail = client.get(f"/characters/1/hunt-analyser/imports/{import_id}").json()
    assert detail["items"][0]["added_kills"] == 9


def test_bestiary_completion_charm_points_and_dashboard(client: TestClient) -> None:
    client.patch("/characters/1/bestiary/1", json={"kills": 1000})
    client.patch("/characters/1/bestiary/2", json={"kills": 2000})

    bestiary = client.get("/characters/1/bestiary").json()
    assert bestiary["total_charm_points"] == 25
    completed = [item for item in bestiary["items"] if item["name"] == "Dragon Lord"][0]
    assert completed["completed"] is True
    assert completed["progress_percent"] == 100

    dashboard = client.get("/characters/1/bestiary/dashboard")
    assert dashboard.status_code == 200
    payload = dashboard.json()
    assert payload["summary"] == {
        "total_creatures": 3,
        "completed": 1,
        "in_progress": 1,
        "not_started": 1,
        "base_charm_points_earned": 25,
        "charm_points_earned": 25,
        "echo_warden_completed": 0,
        "echo_warden_charm_points_earned": 0,
        "animus_masteries": 0,
        "animus_xp_bonus": 0.0,
    }
    assert payload["priority"][0]["name"] == "Werehyaena"


def test_echo_warden_bonus_counts_as_extra_charm_points(client: TestClient) -> None:
    response = client.patch(
        "/characters/1/bestiary/1",
        json={"kills": 1000, "echo_warden_completed": True},
    )
    assert response.status_code == 200

    bestiary = client.get("/characters/1/bestiary").json()
    item = [row for row in bestiary["items"] if row["name"] == "Dragon Lord"][0]
    assert item["echo_warden_completed"] is True
    assert item["base_charm_points_earned"] == 25
    assert item["echo_warden_charm_points_earned"] == 10
    assert item["total_charm_points_earned"] == 35
    assert bestiary["total_charm_points"] == 35

    dashboard = client.get("/characters/1/bestiary/dashboard").json()
    assert dashboard["summary"]["charm_points_earned"] == 35
    assert dashboard["summary"]["echo_warden_completed"] == 1
    assert dashboard["summary"]["echo_warden_charm_points_earned"] == 10


def test_paw_and_fur_tracks_task_progress_and_rank(client: TestClient) -> None:
    client.patch("/characters/1", json={"level": 49})

    overview = client.get("/characters/1/paw-and-fur")
    assert overview.status_code == 200
    payload = overview.json()
    assert payload["source"]["name"] == "TibiaWiki"
    assert payload["summary"]["task_points"] == 0
    assert payload["summary"]["current_rank"]["name"] == "Member"
    crocodile = [task for task in payload["tasks"] if task["slug"] == "crocodile"][0]
    assert crocodile["eligible"] is True
    assert crocodile["amount"] == 300
    assert crocodile["boss"] == "The Snapper"

    updated = client.patch(
        "/characters/1/paw-and-fur/tasks/crocodile",
        json={"kills": 300, "completed_runs": 3, "boss_killed": True, "active": True},
    )
    assert updated.status_code == 200
    updated_payload = updated.json()
    updated_crocodile = [task for task in updated_payload["tasks"] if task["slug"] == "crocodile"][0]
    assert updated_crocodile["kills"] == 300
    assert updated_crocodile["completed_runs"] == 3
    assert updated_crocodile["earned_task_points"] == 3
    assert updated_crocodile["boss_killed"] is True
    assert updated_crocodile["active"] is True
    assert updated_payload["summary"]["task_points"] == 3


def test_hunt_analyser_can_update_active_paw_and_fur_tasks(client: TestClient) -> None:
    client.patch("/characters/1/paw-and-fur/tasks/crocodile", json={"kills": 20, "active": True})
    text = "Killed Monsters:\n  5x crocodile\n  3x dragon lord"

    preview = client.post("/characters/1/hunt-analyser/preview", json={"text": text})
    assert preview.status_code == 200
    preview_payload = preview.json()
    assert preview_payload["paw_fur_matches"] == [
        {
            "task_slug": "crocodile",
            "task_name": "Crocodile",
            "amount": 300,
            "current_kills": 20,
            "suggested_kills": 5,
            "applied_kills": 5,
            "new_kills": 25,
            "remaining_kills": 275,
            "matched_creatures": [{"name": "Crocodile", "kills": 5}],
        }
    ]

    imported = client.post(
        "/characters/1/hunt-analyser/import",
        json={"text": text, "paw_fur_updates": [{"task_slug": "crocodile", "kills": 5}]},
    )
    assert imported.status_code == 200
    assert imported.json()["paw_fur_imported"][0]["new_kills"] == 25

    overview = client.get("/characters/1/paw-and-fur").json()
    crocodile = [task for task in overview["tasks"] if task["slug"] == "crocodile"][0]
    assert crocodile["kills"] == 25


def test_nightmare_task_counts_scion_kills(client: TestClient) -> None:
    client.patch("/characters/1/paw-and-fur/tasks/nightmare", json={"kills": 390, "active": True})
    text = "Killed Monsters:\n  4x nightmare\n  9x nightmare scion"
    preview = client.post("/characters/1/hunt-analyser/preview", json={"text": text}).json()
    match = preview["paw_fur_matches"][0]
    assert match["suggested_kills"] == 13
    assert match["applied_kills"] == 10
    assert match["new_kills"] == 400
    assert {row["name"] for row in match["matched_creatures"]} == {"Nightmare", "Nightmare Scion"}



def test_hunt_planner_suggests_curated_spots_with_density(client: TestClient) -> None:
    client.patch("/characters/1/bestiary/3", json={"kills": 1000})

    response = client.get("/characters/1/hunt-planner/1")
    assert response.status_code == 200
    payload = response.json()
    assert payload["target"]["name"] == "Dragon Lord"
    assert len(payload["suggestions"]) >= 2
    assert {spot["name"] for spot in payload["suggestions"]} >= {"Yalahar Dragons", "Fenrock Dragon Lords"}
    spot = payload["suggestions"][0]
    assert spot["name"] == "Fenrock Dragon Lords"
    assert {creature["name"] for creature in spot["creatures"]} == {"Dragon", "Dragon Lord"}
    dragon_lord = [creature for creature in spot["creatures"] if creature["name"] == "Dragon Lord"][0]
    assert dragon_lord["density"] == "principal"
    assert dragon_lord["useful"] is True
    dragon = [creature for creature in spot["creatures"] if creature["name"] == "Dragon"][0]
    assert dragon["useful"] is False


def test_hunt_suggestions_without_selected_character_ignore_personal_progress(client: TestClient) -> None:
    client.patch("/characters/1/bestiary/3", json={"kills": 1000})
    response = client.get("/creatures/1/hunt-planner")
    assert response.status_code == 200
    payload = response.json()
    assert payload["target"]["name"] == "Dragon Lord"
    assert len(payload["suggestions"]) >= 2
    dragons = [row for spot in payload["suggestions"] for row in spot["creatures"] if row["name"] == "Dragon"]
    assert dragons and all(row["kills"] == 0 and row["useful"] for row in dragons)
    assert client.get("/creatures/999999/hunt-planner").status_code == 404


def test_progress_history_undo_restores_echo_and_blocks_replay(client: TestClient) -> None:
    client.patch("/characters/1/bestiary/1", json={"kills": 25, "echo_warden_completed": True})
    events = client.get("/characters/1/changes").json()
    assert events["total"] == 1 and events["items"][0]["can_undo"]
    event = events["items"][0]
    details = client.get(f"/characters/1/changes/{event['id']}").json()
    assert details["changes"][0]["after"] == {"kills": 25, "echo_warden_completed": True, "animus_mastery": False}
    assert client.post(f"/characters/1/changes/{event['id']}/undo").status_code == 200
    assert client.post(f"/characters/1/changes/{event['id']}/undo").status_code == 409
    row = next(row for row in client.get("/characters/1/bestiary").json()["items"] if row["creature_id"] == 1)
    assert row["kills"] == 0 and row["echo_warden_completed"] is False
    events = client.get("/characters/1/changes").json()["items"]
    assert events[0]["undo_of"] == event["id"] and events[1]["undone_at"]


def test_progress_history_preserves_independent_changes_and_blocks_dependencies(client: TestClient) -> None:
    client.patch("/characters/1/bestiary/1", json={"kills": 10})
    first = client.get("/characters/1/changes").json()["items"][0]["id"]
    client.patch("/characters/1/bestiary/1", json={"kills": 20})
    second = client.get("/characters/1/changes").json()["items"][0]["id"]
    client.patch("/characters/1/bestiary/2", json={"kills": 7})
    assert client.post(f"/characters/1/changes/{first}/undo").status_code == 409
    assert client.post(f"/characters/1/changes/{second}/undo").status_code == 200
    assert client.post(f"/characters/1/changes/{first}/undo").status_code == 200
    rows = {row["creature_id"]: row for row in client.get("/characters/1/bestiary").json()["items"]}
    assert rows[1]["kills"] == 0 and rows[2]["kills"] == 7


def test_undo_hunt_restores_bestiary_boss_tasks_and_removes_loot(client: TestClient) -> None:
    client.patch("/characters/1/paw-and-fur/tasks/crocodile", json={"kills": 20, "active": True})
    text = "Session data: From 2026-08-23, 18:00:00 to 2026-08-23, 18:10:00\nSession: 00:10h\nKilled Monsters:\n  5x crocodile\n  3x dragon lord\n  1x scarlett etzel\nLooted Items:\n  15x a gold coin"
    result = client.post("/characters/1/hunt-analyser/import", json={"text": text, "paw_fur_updates": [{"task_slug": "crocodile", "kills": 5}]})
    assert result.status_code == 200
    event = client.get("/characters/1/changes").json()["items"][0]
    assert event["kind"] == "hunt_import"
    assert client.post(f"/characters/1/changes/{event['id']}/undo").status_code == 200
    assert client.get("/characters/1/hunt-analyser/imports").json() == []
    assert all(row["kills"] == 0 for row in client.get("/characters/1/bestiary").json()["items"])
    assert all(row["kills"] == 0 for row in client.get("/characters/1/bosstiary").json()["items"])
    task = next(row for row in client.get("/characters/1/paw-and-fur").json()["tasks"] if row["slug"] == "crocodile")
    assert task["kills"] == 20 and task["active"]


def test_hunt_edit_and_removal_can_be_undone_without_losing_original_data(client: TestClient) -> None:
    client.post("/characters/1/hunt-analyser/import", json={"text": "Killed Monsters:\n  12x dragon lord\nLooted Items:\n  5x gold coin"})
    hunt = client.get("/characters/1/hunt-analyser/imports").json()[0]
    hunt_id = hunt["id"]
    client.patch(f"/characters/1/hunt-analyser/imports/{hunt_id}/items", json={"creature_id": 1, "kills": 18})
    edit = client.get("/characters/1/changes").json()["items"][0]
    assert client.post(f"/characters/1/changes/{edit['id']}/undo").status_code == 200
    restored = client.get(f"/characters/1/hunt-analyser/imports/{hunt_id}").json()
    assert restored["summary"]["total_kills"] == 12
    client.delete(f"/characters/1/hunt-analyser/imports/{hunt_id}/rollback")
    removed = client.get("/characters/1/changes").json()["items"][0]
    assert client.post(f"/characters/1/changes/{removed['id']}/undo").status_code == 200
    restored = client.get(f"/characters/1/hunt-analyser/imports/{hunt_id}").json()
    assert restored["summary"]["total_kills"] == 12
    assert restored["summary"]["collected_gold"] == hunt["summary"]["collected_gold"]


def test_later_hunts_block_undo_of_the_previous_timeline(client: TestClient) -> None:
    client.post("/characters/1/hunt-analyser/import", json={"text": "Killed Monsters:\n  2x dragon lord"})
    first = client.get("/characters/1/changes").json()["items"][0]["id"]
    client.post("/characters/1/hunt-analyser/import", json={"text": "Killed Monsters:\n  3x werehyaena"})
    assert client.post(f"/characters/1/changes/{first}/undo").status_code == 409


def test_failed_hunt_import_rolls_back_progress_and_does_not_create_history(client: TestClient) -> None:
    result = client.post("/characters/1/hunt-analyser/import", json={
        "text": "Killed Monsters:\n  4x dragon lord",
        "paw_fur_updates": [{"task_slug": "not-a-task", "kills": 3}],
    })
    assert result.status_code == 400
    assert client.get("/characters/1/changes").json()["total"] == 0
    assert client.get("/characters/1/hunt-analyser/imports").json() == []
    assert all(row["kills"] == 0 for row in client.get("/characters/1/bestiary").json()["items"])


@pytest.mark.parametrize("difficulty,points", [("Harmless", 1), ("Trivial", 2), ("Easy", 5), ("Medium", 10), ("Hard", 15), ("Challenging", 30)])
def test_echo_warden_reward_depends_on_difficulty_even_for_rare_creatures(difficulty, points):
    from app.services.bestiary_service import echo_warden_points
    assert echo_warden_points(Creature(name="Example", difficulty=difficulty, kills_required=5)) == points


def test_character_goals_persist_and_validate_without_changing_progress(client: TestClient) -> None:
    assert client.get("/characters/1/goals").json() == {"daily_valid_kills": 0, "weekly_valid_kills": 0, "configured": False}
    saved = client.patch("/characters/1/goals", json={"daily_valid_kills": 100, "weekly_valid_kills": 600})
    assert saved.status_code == 200 and saved.json()["configured"]
    assert client.get("/characters/1/goals").json()["weekly_valid_kills"] == 600
    client.patch("/characters/1/goals", json={"weekly_valid_kills": 0})
    assert client.get("/characters/1/goals").json()["daily_valid_kills"] == 100
    for value in [-1, 1.2, True, 1_000_000_001]:
        assert client.patch("/characters/1/goals", json={"daily_valid_kills": value}).status_code == 422
    assert client.get("/characters/1/changes").json()["total"] == 0
    assert client.delete("/characters/1").status_code == 200


def test_evolution_zero_filled_periods_and_invalid_inputs(client: TestClient) -> None:
    data = client.get("/characters/1/evolution?days=7&tz=UTC").json()
    assert len(data["days"]) == 7
    assert data["summary"]["hunt_valid_kills"] == 0
    assert data["tracking_started_at"] is None
    assert len(client.get("/characters/1/evolution?days=28").json()["days"]) == 28
    assert client.get("/characters/1/evolution?days=8").status_code == 422
    assert client.get("/characters/1/evolution?tz=Bad/Timezone").status_code == 400
    assert client.get("/characters/999999/evolution").status_code == 404


def test_evolution_distinguishes_hunts_from_manual_growth_and_handles_undo(client: TestClient) -> None:
    client.patch("/characters/1/goals", json={"daily_valid_kills": 10, "weekly_valid_kills": 10})
    client.patch("/characters/1/bestiary/1", json={"kills": 990})
    client.post("/characters/1/hunt-analyser/import", json={"text": "Killed Monsters:\n  15x dragon lord"})
    first_hunt = client.get("/characters/1/changes").json()["items"][0]["id"]
    client.post("/characters/1/hunt-analyser/import", json={"text": "Killed Monsters:\n  7x dragon lord"})
    second_hunt = client.get("/characters/1/changes").json()["items"][0]["id"]
    data = client.get("/characters/1/evolution?tz=UTC").json()
    assert data["summary"]["hunt_valid_kills"] == 10
    assert data["summary"]["hunts"] == 2
    assert data["summary"]["goal_days"] == 1
    assert data["summary"]["growth"]["charm_points"] == 25
    assert data["summary"]["growth"]["completed"] == 1
    assert data["week"]["valid_kills"] == 10
    assert data["current"]["valid_kills"] == 1000
    assert data["baseline"]["valid_kills"] == 0
    assert data["since_baseline"]["valid_kills"] == 1000
    assert client.post(f"/characters/1/changes/{second_hunt}/undo").status_code == 200
    assert client.post(f"/characters/1/changes/{first_hunt}/undo").status_code == 200
    data = client.get("/characters/1/evolution?tz=UTC").json()
    assert data["summary"]["hunt_valid_kills"] == 0 and data["summary"]["hunts"] == 0
    assert data["summary"]["growth"]["charm_points"] == 0
    assert data["current"]["valid_kills"] == 990


def test_evolution_uses_local_import_date_across_midnight(client: TestClient) -> None:
    from datetime import datetime, timedelta, timezone
    from app.models import ProgressChange, BestiaryUpdate
    client.post("/characters/1/hunt-analyser/import", json={"text": "Killed Monsters:\n  3x dragon lord"})
    client.post("/characters/1/hunt-analyser/import", json={"text": "Killed Monsters:\n  4x werehyaena"})
    sessions = app.dependency_overrides[get_session]()
    session = next(sessions)
    try:
        hunts = session.exec(select(HuntImport).order_by(HuntImport.id)).all()
        changes = session.exec(select(ProgressChange).order_by(ProgressChange.id)).all()
        updates = session.exec(select(BestiaryUpdate).order_by(BestiaryUpdate.id)).all()
        for index, hour in enumerate([2, 4]):
            at = datetime(2026, 11, 24, hour, 30, tzinfo=timezone.utc)
            hunts[index].created_at = at
            changes[index].created_at = at
            updates[index].created_at = at - timedelta(seconds=1)
        session.commit()
    finally:
        sessions.close()
    data = client.get("/characters/1/evolution?days=7&end=2026-11-24&tz=America/Sao_Paulo").json()
    assert data["days"][-2]["hunt_valid_kills"] == 3
    assert data["days"][-1]["hunt_valid_kills"] == 4
    assert data["days"][-1]["valid_kills"] == 4
    assert data["days"][0]["hunts"] == 0


def test_hunt_objective_crud_is_idempotent_and_does_not_modify_progress(client: TestClient) -> None:
    assert client.get("/characters/1/hunt-objectives").json()["summary"]["saved"] == 0
    for _ in range(2):
        assert client.put("/characters/1/hunt-objectives/1").status_code == 200
    assert client.get("/characters/1/hunt-objectives/ids").json()["creature_ids"] == [1]
    assert client.get("/characters/1/changes").json()["total"] == 0
    assert client.put("/characters/1/hunt-objectives/99999").status_code == 404
    for _ in range(2):
        assert client.delete("/characters/1/hunt-objectives/1").status_code == 200
    assert client.get("/characters/1/hunt-objectives/ids").json()["creature_ids"] == []
    client.put("/characters/1/hunt-objectives/1")
    assert client.delete("/characters/1").status_code == 200


def test_hunt_objectives_combine_real_spots_without_double_counting(client: TestClient) -> None:
    for creature_id in [1, 3]:
        client.put(f"/characters/1/hunt-objectives/{creature_id}")
    data = client.get("/characters/1/hunt-objectives").json()
    assert data["summary"]["active"] == 2
    assert data["summary"]["charm_points"] == 50
    assert len(data["spots"]) == len({spot["slug"] for spot in data["spots"]})
    assert data["spots"][0]["objective_creatures_count"] == 2
    fenrock = next(spot for spot in data["spots"] if spot["name"] == "Fenrock Dragon Lords")
    assert fenrock["objective_charm_points"] == 50
    assert all(spot["confidence"] != "baixa" for spot in data["spots"])
    assert {row["name"] for row in fenrock["creatures"] if row["is_objective"]} == {"Dragon", "Dragon Lord"}


def test_completed_objectives_are_kept_and_undo_reactivates_them(client: TestClient) -> None:
    client.put("/characters/1/hunt-objectives/1")
    client.patch("/characters/1/bestiary/1", json={"kills": 1200})
    event = client.get("/characters/1/changes").json()["items"][0]["id"]
    data = client.get("/characters/1/hunt-objectives").json()
    assert data["summary"]["completed"] == 1 and data["summary"]["active"] == 0
    assert data["summary"]["charm_points"] == 0 and data["spots"] == []
    assert len(data["items"]) == 1
    client.post(f"/characters/1/changes/{event}/undo")
    data = client.get("/characters/1/hunt-objectives").json()
    assert data["summary"]["active"] == 1 and data["spots"]


def test_objective_without_curated_spot_does_not_get_a_generic_location(client: TestClient) -> None:
    sessions = app.dependency_overrides[get_session]()
    session = next(sessions)
    try:
        session.add(Creature(id=999, name="QA No Known Spot", kills_required=500, charm_points=15))
        session.commit()
    finally:
        sessions.close()
    client.put("/characters/1/hunt-objectives/999")
    data = client.get("/characters/1/hunt-objectives").json()
    assert data["summary"]["without_spots"] == 1
    assert data["spots"] == [] and not data["items"][0]["has_spots"]


def test_new_hunt_planner_spots_are_verified_and_targeted() -> None:
    from app.services.hunt_planner import HUNT_SPOTS

    expected = {
        "edron-cyclopolis": {"Cyclops", "Cyclops Drone", "Cyclops Smith"},
        "mount-sternum-cyclops": {"Cyclops", "Cyclops Drone", "Cyclops Smith"},
        "yalahar-magician-academy": {"Dark Apprentice", "Dark Magician", "Mad Scientist"},
        "yalahar-factory-golems": {"Damaged Worker Golem", "Worker Golem"},
        "drefia-vampire-crypts": {"Vampire", "Vampire Bride", "Vampire Viscount"},
        "tiquanda-laboratory": {"Carniphila", "Haunted Treeling", "Swampling"},
        "forbidden-lands-tiquanda": {"Massive Earth Elemental", "Stone Golem", "Giant Spider"},
        "krailos-spider-lair": {"Brimstone Bug", "Wailing Widow", "Giant Spider"},
        "carlin-cults-of-tibia": {"Cult Believer", "Renegade Knight", "Vile Grandmaster"},
        "exotic-cave": {"Exotic Bat", "Exotic Cave Spider"},
        "middle-spike": {"Clay Guardian", "Crystalcrusher", "Earth Elemental"},
        "nibelor-crystal-spiders": {"Crystal Spider", "Ice Golem"},
        "lions-rock": {"Noble Lion", "Roaring Lion"},
        "meriana-gargoyle-sanctuary": {"Gargoyle", "Stone Golem", "Thornback Tortoise"},
        "yalahar-sunken-quarter": {"Quara Constrictor", "Quara Hydromancer", "Quara Predator"},
        "oramond-west": {"Blood Beast", "Devourer", "Rot Elemental", "Glooth Blob"},
        "another-dimension-yielothax": {"Yielothax"},
        "darama-dragon-lair": {"Dragon", "Dragon Lord", "Dragon Hatchling"},
        "feyrist-meadows-day": {"Faun", "Nymph", "Pixie", "Pooka", "Swan Maiden", "Wisp"},
        "feyrist-meadows-night": {"Dark Faun", "Nymph", "Pixie", "Swan Maiden", "Twisted Pooka", "Wisp"},
        "feyrist-underground": {"Boogy", "Dark Faun", "Twisted Pooka"},
        "feyrist-mountains": {"Enfeebled Silencer", "Weakened Frazzlemaw"},
        "feyrist-nightmare": {"Enfeebled Silencer", "Weakened Frazzlemaw"},
        "hive-surface": {"Crawler", "Spitter", "Swarmer", "Waspoid", "Insectoid Worker"},
        "hive-main-structure": {"Kollos", "Spidris", "Spidris Elite", "Hive Overseer"},
        "deepling-temple-complex": {"Deepling Worker", "Deepling Warrior", "Deepling Spellsinger", "Deepling Guard"},
        "drowned-library": {"Deepling Elite", "Deepling Master Librarian", "Deepling Tyrant"},
        "tyrsung-jotunar": {"Frost Giant", "Frost Giantess"},
        "helheim-upper-floors": {"Ghoul", "Mummy", "Demon Skeleton", "Crypt Shambler", "Bonebeast"},
        "helheim-lower-floors": {"Bonebeast", "Bonelord", "Elder Bonelord", "Braindeath"},
        "krailos-nightmares": {"Nightmare", "Nightmare Scion", "Undead Gladiator"},
        "krailos-steppe": {"Ogre Brute", "Ogre Savage", "Ogre Shaman", "Clomp"},
        "plains-of-havoc-surface": {"Giant Spider", "Cyclops", "Wyvern", "Orc Berserker"},
        "plains-of-havoc-dragon-lair": {"Dragon"},
        "isle-of-the-kings-catacombs": {"Monk (Creature)", "Demon Skeleton", "Stalker", "Ghost", "Ghoul", "Mummy"},
        "gnome-deep-hub-ravenous-lava-lurkers": {"Ravenous Lava Lurker"},
        "drefia-wyrm-caves": {"Wyrm", "Elder Wyrm"},
        "iksupan": {"Iks Aucar", "Iks Chuka", "Iks Churrascan", "Iks Pututu", "Iks Yapunac"},
        "yalahar-grim-reapers": {"Grim Reaper"},
        "glooth-tower": {"Glooth Golem", "Rustheap Golem", "Metal Gargoyle"},
        "warzone-1": {"Armadile", "Hideous Fungus", "Humongous Fungus", "Stone Devourer"},
        "warzone-2": {"Infected Weeper", "Lava Golem", "Lost Berserker", "Magma Crawler", "Weeper"},
        "warzone-3": {"Cliff Strider", "Ironblight", "Orewalker"},
        "warzone-4": {"Chasm Spawn", "Drillworm", "Elder Wyrm", "Lava Lurker", "Mole"},
        "warzone-5": {"Cave Devourer", "High Voltage Elemental", "Tunnel Tyrant"},
        "warzone-6": {"Deepworm", "Diremaw", "Mole"},
        "asura-palace": {"Dawnfire Asura", "Midnight Asura", "Frost Flower Asura"},
        "poacher-lair": {"Gloom Wolf", "Ghost Wolf", "Boar", "Bear", "War Wolf", "Wolf", "Hunter", "Poacher", "Wyvern"},
        "aragonia-pirates": {"Pirate Quartermaster", "Pirate Cook", "Pirate Gunner", "Pirate Navigator", "Sea Captain"},
        "muglex-camp": {"Muglex Clan Footman", "Muglex Clan Assassin", "Deer"},
        "cormaya-surface": {"Fox", "Badger", "Bat", "Deer", "Leaf Golem", "Rabbit", "Seagull", "Wasp"},
        "darashia-dromedaries": {"Dromedary"},
        "hidden-lizard-temple": {"Lizard Magician", "Lizard Commander", "Lizard Executioner", "Lizard Henchman", "Lizard Swordmaster"},
        "crimson-court": {"Infernoid Soul", "Infernoid Blob", "Infernoid Hound", "Infernoid Spiritual"},
        "zao-steppe-surface": {"Terror Bird", "Gnarlhound", "Hyaena", "Insect Swarm", "Sandcrawler"},
    }
    spots = {spot.slug: spot for spot in HUNT_SPOTS}
    for slug, required_creatures in expected.items():
        spot = spots[slug]
        assert spot.confidence == "alta"
        assert spot.source.startswith("TibiaWiki:")
        assert required_creatures <= {creature.name for creature in spot.creatures}


def test_creature_sync_upserts_without_destroying_progress(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import creature_sync
    from app.services.creature_sync import NormalizedCreature

    def fake_fetch() -> list[NormalizedCreature]:
        return [
            NormalizedCreature("Dragon Lord", "Dragon", "Hard", 1000, 30, "1"),
            NormalizedCreature("Hydra", "Reptile", "Hard", 2500, 50, "3"),
        ]

    monkeypatch.setattr(creature_sync, "fetch_bestiary_creatures", fake_fetch)
    client.patch("/characters/1/bestiary/1", json={"kills": 800})

    response = client.post("/admin/creatures/sync")
    assert response.status_code == 200
    assert response.json()["created"] == 1
    assert response.json()["updated"] == 1

    with next(app.dependency_overrides[get_session]()) as session:
        progress = session.exec(select(BestiaryProgress).where(BestiaryProgress.creature_id == 1)).first()
        creature = session.exec(select(Creature).where(Creature.name == "Dragon Lord")).first()
        assert progress.kills == 800
        assert creature.charm_points == 30


def test_creature_sync_uses_final_level_requirement_instead_of_sum() -> None:
    from app.services.creature_sync import normalize_creature

    creature = normalize_creature(
        {
            "creatureId": 334,
            "creatureName": "Crab",
            "className": "Aquatic",
            "difficulty": "Easy",
            "charmPoints": 15,
            "totalKillsRequired": 775,
            "levelRequirements": [
                {"level": 1, "name": "First", "killsRequired": 25},
                {"level": 2, "name": "Second", "killsRequired": 250},
                {"level": 3, "name": "Final", "killsRequired": 500},
            ],
        }
    )

    assert creature.kills_required == 500


def test_creature_sync_overrides_audited_stage_data() -> None:
    from app.services.creature_sync import normalize_creature

    audited_creatures = {
        "Sea Captain": ((25, 250, 500), 15),
        "Lizard Commander": ((25, 250, 500), 15),
        "Starving Wolf": ((25, 250, 500), 15),
        "Crypt Defiler": ((25, 250, 500), 15),
        "Ghoulish Hyaena": ((50, 500, 1000), 25),
        "Kollos": ((50, 500, 1000), 25),
        "Orger": ((50, 500, 1000), 25),
        "Percht": ((50, 500, 1000), 25),
        "Renegade Quara Constrictor": ((50, 500, 1000), 25),
        "Renegade Quara Hydromancer": ((50, 500, 1000), 25),
        "Renegade Quara Mantassin": ((50, 500, 1000), 25),
        "Renegade Quara Pincher": ((50, 500, 1000), 25),
        "Renegade Quara Predator": ((50, 500, 1000), 25),
        "Roast Pork": ((50, 500, 1000), 25),
        "Sacred Spider": ((50, 500, 1000), 25),
        "Sandstone Scorpion": ((50, 500, 1000), 25),
        "Schiach": ((50, 500, 1000), 25),
        "Shaburak Lord": ((50, 500, 1000), 25),
        "Shaburak Prince": ((50, 500, 1000), 25),
        "Spidris": ((50, 500, 1000), 25),
        "Spidris Elite": ((50, 500, 1000), 25),
        "Tomb Servant": ((50, 500, 1000), 25),
        "Deepling Tyrant": ((100, 1000, 2500), 50),
        "Horse (Taupe)": ((10, 100, 250), 5),
        "Wild Horse": ((10, 100, 250), 5),
        "White Deer": ((10, 100, 250), 5),
    }

    for name, (expected_stages, expected_charm_points) in audited_creatures.items():
        creature = normalize_creature(
            {
                "creatureId": 1,
                "creatureName": name,
                "className": "Unknown",
                "difficulty": "Unknown",
                "charmPoints": 100,
                "totalKillsRequired": 10,
                "levelRequirements": [
                    {"level": 1, "name": "First", "killsRequired": 2},
                    {"level": 2, "name": "Second", "killsRequired": 3},
                    {"level": 3, "name": "Final", "killsRequired": 5},
                ],
            }
        )

        assert (
            creature.stage_1_kills,
            creature.stage_2_kills,
            creature.stage_3_kills,
        ) == expected_stages
        assert creature.kills_required == expected_stages[-1]
        assert creature.charm_points == expected_charm_points


def test_creature_sync_adds_supplemental_inkborn_creatures(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import creature_sync

    monkeypatch.setattr(creature_sync, "_fetch_paginated", lambda url, list_key: [])

    creatures = creature_sync.fetch_bestiary_creatures()
    inkborn = [creature for creature in creatures if creature.bestiary_class == "Inkborn"]

    assert len(inkborn) == 22
    assert {creature.name for creature in inkborn} >= {"Biting Book", "Flying Book", "Ink Splash"}

    flying_book = next(creature for creature in inkborn if creature.name == "Flying Book")
    assert flying_book.difficulty == "Medium"
    assert flying_book.kills_required == 1000
    assert flying_book.charm_points == 25

    biting_book = next(creature for creature in inkborn if creature.name == "Biting Book")
    assert biting_book.difficulty == "Hard"
    assert biting_book.kills_required == 2500
    assert biting_book.charm_points == 50


def test_boss_reference_endpoint_handles_missing_source(client, monkeypatch):
    from app.services import boss_details
    monkeypatch.setattr(boss_details, "get_boss_details", lambda name, **kwargs: {"name": name, "location": "Reference location"})
    response = client.get("/bosses/1/details")
    assert response.status_code == 200
    assert response.json()["location"] == "Reference location"
    assert client.get("/bosses/999999/details").status_code == 404
    def unavailable(name, **kwargs):
        raise TimeoutError()
    monkeypatch.setattr(boss_details, "get_boss_details", unavailable)
    assert client.get("/bosses/1/details").status_code == 502


def test_boss_objectives_persist_without_changing_progress(client):
    path = "/characters/1/boss-objectives"
    before = client.get("/characters/1/bosstiary").json()
    assert client.get(path).json() == {"boss_ids": []}
    assert client.put(path + "/1").status_code == 200
    assert client.put(path + "/1").status_code == 200
    assert client.get(path).json() == {"boss_ids": [1]}
    assert client.get("/characters/1/bosstiary").json() == before
    assert client.put(path + "/999999").status_code == 404
    assert client.get("/characters/99999/boss-objectives").status_code == 404
    assert client.delete(path + "/1").status_code == 200
    assert client.delete(path + "/1").status_code == 200
    assert client.get(path).json() == {"boss_ids": []}


def test_deleting_character_removes_boss_objectives(client):
    from app.models import BossObjective
    new = client.post("/characters", json={"name": "Boss Favorites"}).json()["id"]
    assert client.put(f"/characters/{new}/boss-objectives/1").status_code == 200
    assert client.delete(f"/characters/{new}").status_code == 200
    sessions = app.dependency_overrides[get_session]()
    with next(sessions) as session:
        assert session.get(BossObjective, (new, 1)) is None
    sessions.close()


def test_creature_combat_endpoint_validates_catalogue_and_source_failures(client, monkeypatch):
    from app.services import boss_details
    monkeypatch.setattr(boss_details, "get_creature_combat", lambda name: {"name": name, "resistances": {"firePercent": 0}, "resistance_uncertain": []})
    result = client.get("/creatures/1/combat")
    assert result.status_code == 200
    assert result.json()["name"] == "Dragon Lord"
    assert result.json()["resistances"]["firePercent"] == 0
    assert client.get("/creatures/99999/combat").status_code == 404
    def unavailable(name, **kwargs):
        raise TimeoutError()
    monkeypatch.setattr(boss_details, "get_creature_combat", unavailable)
    assert client.get("/creatures/1/combat").status_code == 502


def overlap_report(start, end, kills, coins=0):
    return (f'Session data: From 2026-12-04, {start} to 2026-12-04, {end}\n'
            f'Killed Monsters:\n  {kills}x dragon lord\nLooted Items:\n  {coins}x a gold coin\n')


def test_accumulated_analyser_subtracts_all_three_imported_segments(client):
    path='/characters/1/hunt-analyser/'
    for end,kills,coins in [('10:30:00',10,100),('11:00:00',18,180),('11:30:00',25,250)]:
        report=overlap_report('10:00:00',end,kills,coins)
        assert client.post(path+'import',json={'text':report}).status_code==200
    report=overlap_report('10:00:00','12:00:00',30,300)
    preview=client.post(path+'preview',json={'text':report}).json()
    assert preview['differential']['previous_import_ids']==[1,2,3]
    assert preview['summary']['total_kills']==5
    assert preview['summary']['duration_seconds']==1800
    assert preview['loot_items'][0]['amount']==50
    assert client.post(path+'impact',json={'text':report}).json()['valid_kills']==5
    assert client.post(path+'import',json={'text':report}).status_code==200
    # Identical full range cannot be applied a second time, even after correction.
    duplicate=client.post(path+'preview',json={'text':report}).json()
    assert duplicate['duplicated'] and duplicate['differential']['fully_imported']
    assert client.post(path+'import',json={'text':report}).status_code==409
    assert client.post(path+'import',json={'text':report,'adjustments':[{'creature_id':1,'kills':50}]}).status_code in (400,409)
    assert len(client.get(path+'imports').json())==4
    assert next(row for row in client.get('/characters/1/bestiary').json()['items'] if row['creature_id']==1)['kills']==30


def test_contained_hunts_with_gaps_use_only_uncovered_duration(client):
    path='/characters/1/hunt-analyser/'
    for start,end,kills in [('10:00:00','10:20:00',4),('10:40:00','11:00:00',6)]:
        assert client.post(path+'import',json={'text':overlap_report(start,end,kills)}).status_code==200
    report=overlap_report('10:00:00','11:20:00',18)
    preview=client.post(path+'preview',json={'text':report}).json()
    assert preview['summary']['total_kills']==8
    assert preview['summary']['duration_seconds']==2400
    assert preview['summary']['kills_per_hour']==12
    assert len(preview['differential']['uncovered_periods'])==2
    assert client.post(path+'import',json={'text':report}).status_code==200
    # Stored disjoint intervals remain usable for the next cumulative snapshot.
    later=overlap_report('10:00:00','11:40:00',22)
    later_preview=client.post(path+'preview',json={'text':later}).json()
    assert later_preview['summary']['total_kills']==4
    assert later_preview['summary']['duration_seconds']==1200
    assert next(row for row in client.get(path+'imports').json() if row['id']==3)['summary']['duration_seconds']==2400


def test_analyser_baseline_preserves_manual_bonus_adjustments(client):
    path='/characters/1/hunt-analyser/'
    first=overlap_report('10:00:00','10:30:00',10,100)
    assert client.post(path+'import',json={'text':first,'adjustments':[{'creature_id':1,'kills':12}]}).status_code==200
    report=overlap_report('10:00:00','11:00:00',18,180)
    preview=client.post(path+'preview',json={'text':report}).json()
    assert preview['summary']['total_kills']==8  # analyser 18 minus original 10, not corrected 12
    assert client.post(path+'import',json={'text':report}).status_code==200
    assert next(row for row in client.get('/characters/1/bestiary').json()['items'] if row['creature_id']==1)['kills']==20


def test_partial_overlap_and_decreasing_counters_block_without_writes(client):
    path='/characters/1/hunt-analyser/'
    first=overlap_report('10:00:00','11:00:00',10,100)
    assert client.post(path+'import',json={'text':first}).status_code==200
    for report in [overlap_report('10:30:00','11:30:00',20,200),
                   overlap_report('10:00:00','11:30:00',9,100),
                   overlap_report('10:00:00','11:00:00',11,100)]:
        for action in ('preview','impact','import'):
            assert client.post(path+action,json={'text':report}).status_code==409
    assert len(client.get(path+'imports').json())==1
    # Adjacent ranges do not overlap.
    assert client.post(path+'import',json={'text':overlap_report('11:00:00','11:30:00',5)}).status_code==200


def test_legacy_hunts_and_other_characters_are_handled_independently(client):
    path='/characters/1/hunt-analyser/'
    first=overlap_report('10:00:00','10:30:00',10,100)
    assert client.post(path+'import',json={'text':first}).status_code==200
    sessions=app.dependency_overrides[get_session]();session=next(sessions)
    try:
        hunt=session.exec(select(HuntImport)).first();hunt.analyser_data_json='';session.add(hunt);session.commit()
    finally:
        sessions.close()
    report=overlap_report('10:00:00','11:00:00',18,180)
    assert client.post(path+'preview',json={'text':report}).json()['summary']['total_kills']==8
    other=client.post('/characters',json={'name':'Separate Timeline'}).json()['id']
    preview=client.post(f'/characters/{other}/hunt-analyser/preview',json={'text':report}).json()
    assert preview['differential'] is None and preview['summary']['total_kills']==18


def test_extended_report_without_new_kills_never_reimports_old_counts(client):
    path='/characters/1/hunt-analyser/'
    assert client.post(path+'import',json={'text':overlap_report('10:00:00','10:30:00',10,100)}).status_code==200
    report=overlap_report('10:00:00','11:00:00',10,100)
    preview=client.post(path+'preview',json={'text':report}).json()
    assert preview['summary']['total_kills']==0 and preview['loot_items']==[]
    assert client.post(path+'import',json={'text':report}).status_code==200
    assert client.post(path+'import',json={'text':report}).status_code==409
    assert next(row for row in client.get('/characters/1/bestiary').json()['items'] if row['creature_id']==1)['kills']==10


def test_hunt_history_is_paginated_lightweight_and_matches_stored_summary(client, monkeypatch):
    from app.services import hunt_service
    from sqlalchemy import event
    path='/characters/1/hunt-analyser/'
    for day,kills in [(1,10),(2,20),(3,30)]:
        report=f'Session data: From 2026-12-0{day}, 10:00:00 to 2026-12-0{day}, 10:30:00\nKilled Monsters:\n  {kills}x dragon lord\nLooted Items:\n  20x a gold coin'
        assert client.post(path+'import',json={'text':report}).status_code==200
    expected=client.get(path+'imports').json()[0]['summary']
    def no_enrichment(*args,**kwargs):
        raise AssertionError('History list must not enrich loot or fetch external item references')
    monkeypatch.setattr(hunt_service,'_enrich_hunt_loot',no_enrichment)
    sessions=app.dependency_overrides[get_session]();session=next(sessions)
    queries=[]
    def record(connection,cursor,statement,*args):
        if statement.lstrip().upper().startswith('SELECT'):
            queries.append(statement)
    event.listen(session.bind,'before_cursor_execute',record)
    try:
        first=client.get(path+'history?page=1&page_size=2')
        assert first.status_code==200
        data=first.json()
        assert data['total']==3 and data['page_size']==2
        assert len(data['items'])==2
        assert len(queries)<=7
        summary=data['items'][0]['summary']
        for key in ('total_kills','significant_kills','duration_seconds','kills_per_hour','collected_gold','looted_item_quantity','matched_creatures'):
            assert summary[key]==expected[key]
        second=client.get(path+'history?page=2&page_size=2').json()
        assert len(second['items'])==1
        assert {row['id'] for row in data['items']}.isdisjoint(row['id'] for row in second['items'])
        assert client.get(path+'history?page=9').json()['items']==[]
    finally:
        event.remove(session.bind,'before_cursor_execute',record);sessions.close()
    assert client.get(path+'history?page_size=51').status_code==422
    assert client.get(path+'history?page=0').status_code==422
    other=client.post('/characters',json={'name':'Empty History'}).json()['id']
    assert client.get(f'/characters/{other}/hunt-analyser/history').json()['total']==0


@pytest.fixture
def spot_catalog(monkeypatch):
    from app.services import hunt_planner
    from app.services.hunt_planner import HuntSpot, SpotCreature
    monkeypatch.setattr(hunt_planner,'HUNT_SPOTS',(
        HuntSpot('verified-test','Dragon Cave','Edron','50+','Check access',(), 'alta','TibiaWiki: test reference',
                 (SpotCreature('Dragon Lord','principal'),SpotCreature('Dragon','média'))),
        HuntSpot('incidental','Path','Road','8+','Road',(), 'alta','TibiaWiki: test reference',
                 (SpotCreature('Dragon Lord','baixa'),)),
    ))
    return 'verified-test'


def metrics_report(end, kills, raw, xp, loot, supplies):
    return (f'Session data: From 2026-12-04, 10:00:00 to 2026-12-04, {end}\n'
            f'Raw XP Gain: {raw}\nXP Gain: {xp}\nLoot: {loot}\nSupplies: {supplies}\nBalance: {loot-supplies}\n'
            f'Killed Monsters:\n  {kills}x dragon lord\nLooted Items:\n  {kills}x a gold coin')


def test_spot_suggestion_requires_confirmation_and_rejects_unknown_spots(client,spot_catalog):
    path='/characters/1/hunt-analyser/'
    report=metrics_report('10:30:00',10,1000,1500,100,200)
    preview=client.post(path+'preview',json={'text':report}).json()
    assert [row['slug'] for row in preview['spot_suggestions']]==[spot_catalog]
    assert preview['summary']['raw_xp_per_hour']==2000
    assert preview['summary']['balance']==-100
    assert client.post(path+'import',json={'text':report,'spot_slug':'missing'}).status_code==422
    assert client.post(path+'import',json={'text':report}).status_code==200
    assert client.get(path+'history').json()['items'][0]['spot_slug'] is None
    assert client.patch(path+'imports/1/spot',json={'spot_slug':spot_catalog}).status_code==200
    detail=client.get(path+'imports/1').json()
    assert detail['spot']['name']=='Dragon Cave' and detail['spot_slug']==spot_catalog
    assert client.get(path+'spots').json()[0]['hunt_count']==1
    assert client.patch(path+'imports/1/spot',json={'spot_slug':None}).status_code==200
    assert client.get(path+'history?spot_slug=none').json()['total']==1


def test_spot_comparison_uses_differential_metrics_and_weighted_rates(client,spot_catalog):
    path='/characters/1/hunt-analyser/'
    for end,kills,raw,xp,loot,supplies in [('10:30:00',10,1000,1500,100,200),('11:00:00',18,5000,7500,500,300),('11:30:00',25,6000,9000,700,400)]:
        report=metrics_report(end,kills,raw,xp,loot,supplies)
        assert client.post(path+'import',json={'text':report,'spot_slug':spot_catalog}).status_code==200
    history=client.get(path+f'history?spot_slug={spot_catalog}&page_size=1').json()
    assert history['total']==3 and len(history['items'])==1
    last=history['items'][0]['summary']
    assert last['raw_xp_gain']==1000 and last['xp_gain']==1500
    assert last['loot']==200 and last['supplies']==100 and last['balance']==100
    assert last['raw_xp_per_hour']==2000
    aggregate=history['comparison']
    assert aggregate['sessions']==3 and aggregate['raw_xp_gain']['total']==6000
    assert aggregate['raw_xp_gain']['per_hour']==4000
    assert aggregate['xp_gain']['total']==9000
    assert aggregate['balance']['total']==300 and aggregate['balance']['per_hour']==200
    # A different character cannot see these associated sessions.
    other=client.post('/characters',json={'name':'Other Spot Owner'}).json()['id']
    assert client.get(f'/characters/{other}/hunt-analyser/history?spot_slug={spot_catalog}').json()['comparison']['sessions']==0


def test_missing_legacy_metrics_are_unavailable_not_zero(client,spot_catalog):
    path='/characters/1/hunt-analyser/'
    assert client.post(path+'import',json={'text':overlap_report('10:00:00','10:30:00',10)}).status_code==200
    report=metrics_report('11:00:00',18,5000,7500,500,300)
    preview=client.post(path+'preview',json={'text':report}).json()
    assert preview['summary']['raw_xp_gain'] is None and preview['summary']['raw_xp_per_hour'] is None
    assert preview['summary']['balance'] is None
    assert client.post(path+'import',json={'text':report,'spot_slug':spot_catalog}).status_code==200
    comparison=client.get(path+f'history?spot_slug={spot_catalog}').json()['comparison']
    assert comparison['raw_xp_gain']['total'] is None and comparison['raw_xp_gain']['known_sessions']==0


def test_spot_rates_weight_durations_and_keep_json_statistics(client,spot_catalog):
    import json
    path='/characters/1/hunt-analyser/'
    payload={'Session start':'2026-12-05, 10:00:00','Session end':'2026-12-05, 11:30:00',
             'Session length':'01:30h','Raw XP Gain':6000,'XP Gain':9000,'Loot':100,'Supplies':200,'Balance':-100,
             'Killed Monsters':{'dragon lord':10}}
    assert client.post(path+'import',json={'text':json.dumps(payload),'spot_slug':spot_catalog}).status_code==200
    second=metrics_report('10:30:00',10,6000,9000,300,100).replace('2026-12-04','2026-12-06')
    assert client.post(path+'import',json={'text':second,'spot_slug':spot_catalog}).status_code==200
    data=client.get(path+f'history?spot_slug={spot_catalog}').json()
    assert data['comparison']['raw_xp_gain']['per_hour']==6000  # (6000+6000)/2 hours, not mean(4000,12000)
    assert data['comparison']['xp_gain']['total']==18000
    assert data['comparison']['balance']['total']==100
    # The association can be undone independently of the kill counts.
    assert client.patch(path+'imports/1/spot',json={'spot_slug':None}).status_code==200
    event=next(row for row in client.get('/characters/1/changes').json()['items'] if row['kind']=='hunt_spot')
    assert client.post(f"/characters/1/changes/{event['id']}/undo").status_code==200
    assert client.get(path+'imports/1').json()['spot_slug']==spot_catalog



def test_optional_spot_migration_keeps_older_hunt_journal_reversible(client):
    import json
    from app.models import ProgressChange
    assert client.post('/characters/1/hunt-analyser/import',json={'text':'Killed Monsters:\n  5x dragon lord'}).status_code==200
    sessions=app.dependency_overrides[get_session]();session=next(sessions)
    try:
        event=session.exec(select(ProgressChange).where(ProgressChange.kind=='hunt_import')).first()
        changes=json.loads(event.changes_json)
        for change in changes:
            if change['kind']=='hunt' and change['after']:
                change['after'].pop('spot_slug',None)
        event.changes_json=json.dumps(changes);session.add(event);session.commit()
        event_id=event.id
    finally:
        sessions.close()
    detail=client.get(f'/characters/1/changes/{event_id}').json()
    assert detail['can_undo'] is True
    assert client.post(f'/characters/1/changes/{event_id}/undo').status_code==200


def test_personalized_hunt_goals_validate_and_allow_untested_exploration(client):
    base='/characters/1/hunt-planner/recommendations'
    assert client.get(base+'?goal=invalid').status_code==422
    assert client.get(base+'?history_filter=invalid').status_code==422
    data=client.get(base+'?goal=xp&history_filter=untested').json()
    assert data['goal']=='xp' and data['history_filter']=='untested'
    assert all(row['performance'] is None for row in data['spots'])


def test_candia_planner_returns_regular_creatures_and_respects_completion(client):
    names=['Candy Horror','Nibblemaw','Honey Elemental','Angry Sugar Fairy','Candy Floss Elemental','Goggle Cake','Fruit Drop','Sugar Cube Worker','Cream Blob','Truffle','Truffle Cook']
    with next(app.dependency_overrides[get_session]()) as session:
        for index,name in enumerate(names,100):
            session.add(Creature(id=index,name=name,kills_required=2500,charm_points=50))
        session.commit()
    mines=client.get('/characters/1/hunt-planner/100').json()
    spot=next(s for s in mines['suggestions'] if s['slug']=='candia-chocolate-mines')
    assert {c['name'] for c in spot['creatures']}==set(names[:3]+names[6:8])
    assert spot['missing_from_catalog']==[] and spot['useful_creatures_count']==5
    assert all(c['is_target']==(c['name']=='Candy Horror') for c in spot['creatures'])
    assert client.patch('/characters/1/bestiary/102',json={'kills':2500}).status_code==200
    spot=next(s for s in client.get('/characters/1/hunt-planner/100').json()['suggestions'] if s['slug']=='candia-chocolate-mines')
    assert spot['useful_creatures_count']==4
    assert next(c for c in spot['creatures'] if c['name']=='Honey Elemental')['completed']
    desserts=client.get('/characters/1/hunt-planner/103').json()
    spot=next(s for s in desserts['suggestions'] if s['slug']=='candia-dessert-dungeons')
    assert {c['name'] for c in spot['creatures']}==set(names[3:6]+[names[6]]+names[8:])
    assert spot['missing_from_catalog']==[] and spot['useful_creatures_count']==7
    assert all('Sugar Daddy'!=c['name'] and 'Sugar Mommy'!=c['name'] for c in spot['creatures'])
