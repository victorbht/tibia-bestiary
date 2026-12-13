from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import BestiaryProgress, BosstiaryProgress, HuntImport, Creature


def get(client, who="alice"):
    response = client.get("/online/achievements", headers=headers(who))
    assert response.status_code == 200, response.text
    return response.json()


def test_achievements_are_private_and_exclude_overkills(online):
    assert online.get("/online/achievements").status_code == 401
    assert get(online)["unlocked"] == 0
    online.patch("/characters/1/bestiary/1", headers=headers(), json={"kills": 5000, "echo_warden_completed": True})
    own = get(online)
    assert own["metrics"] == {"valid_kills": 1000, "completed": 1, "echo": 1, "bosses": 0, "hunts": 0,
                              "explored": 1, "classes": 0, "charm": 25, "boss_points": 0, "streak": 0, "animus": 0, "quests": 0, "accesses": 0, "market_quotes": 0, "market_days": 0, "market_assets": 0}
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
    assert data["metrics"] == {"valid_kills": 800, "completed": 0, "echo": 1, "bosses": 1, "hunts": 1,
                               "explored": 1, "classes": 0, "charm": 0, "boss_points": 100, "streak": 0, "animus": 0, "quests": 0, "accesses": 0, "market_quotes": 0, "market_days": 0, "market_assets": 0}
    assert data["total"] == 80
    assert len({item["id"] for item in data["items"]}) == 68
    assert data["secret_locked"] == 12
    assert all(0 <= item["percent"] <= 100 for item in data["items"])
    assert all(item["unlocked"] == (item["current"] >= item["target"]) for item in data["items"])
    online.delete(f"/characters/{second}", headers=headers())
    assert get(online)["metrics"]["valid_kills"] == 600


def test_account_badge_sharing_is_opt_in_and_not_toggled_by_character_visibility(online):
    endpoint = "/online/appearance"
    assert online.patch(endpoint, headers=headers(), json={"badges_public": "false"}).status_code == 422
    assert online.patch('/online/characters/1/badges-visibility', headers=headers(), json={"public": True}).status_code == 409
    online.patch("/online/characters/1/visibility", headers=headers(), json={"public": True})
    assert online.get("/online/profiles/1", headers=headers("bob")).json()["badges"] == {"shared": False}
    assert online.patch(endpoint, headers=headers(), json={"badges_public": True}).status_code == 200
    assert online.get("/online/profiles/1", headers=headers("bob")).json()["badges"]["shared"] is True
    online.patch("/online/characters/1/visibility", headers=headers(), json={"public": False})
    assert online.get("/online/profiles/1", headers=headers("bob")).status_code == 404
    online.patch("/online/characters/1/visibility", headers=headers(), json={"public": True})
    assert online.get("/online/profiles/1", headers=headers("bob")).json()["badges"]["shared"] is True
    online.patch(endpoint, headers=headers(), json={"badges_public": False})
    assert online.get("/online/profiles/1", headers=headers("bob")).json()["badges"] == {"shared": False}


def test_public_badges_use_account_progress_without_exposing_private_characters(online):
    private = online.post("/characters", headers=headers(), json={"name": "Secret Alice", "guild_public":False}).json()["id"]
    online.patch(f"/characters/{private}/bestiary/1", headers=headers(), json={"kills": 1000, "echo_warden_completed": True})
    online.patch("/characters/2/bestiary/1", headers=headers("bob"), json={"kills": 1000, "echo_warden_completed": True})
    for char, who in ((1, "alice"), (2, "bob")):
        online.patch(f"/online/characters/{char}/visibility", headers=headers(who), json={"public": True})
        online.patch('/online/appearance', headers=headers(who), json={"badges_public": True})
    assert get(online)["unlocked"] == 3
    assert online.get("/online/profiles/1", headers=headers("bob")).json()["badges"]["unlocked"] == 3
    result = online.get("/online/profiles/2/compare?mine=1", headers=headers()).json()["badges"]
    assert result["mine"]["unlocked"] == 3
    assert result["theirs"]["unlocked"] == 3
    assert all("current" not in item and "percent" not in item for item in result["theirs"]["items"])
    online.patch('/online/appearance', headers=headers("bob"), json={"badges_public": False})
    assert online.get("/online/profiles/2/compare?mine=1", headers=headers()).json()["badges"]["theirs"] == {"shared": False}


def seed_tiny_collection(online, *, split_character=None, final_kills=4):
    names = ["Rat", "Cave Rat", "Bug", "Spider", "Poison Spider"]
    for session in app.dependency_overrides[get_session]():
        for index, name in enumerate(names):
            session.add(Creature(id=100 + index, name=name, kills_required=5, charm_points=5))
        session.commit()
        for index in range(5):
            session.add(BestiaryProgress(character_id=split_character if split_character and index < 2 else 1,
                creature_id=100 + index, kills=5 if index < 4 else final_kills))
        session.commit()


def test_locked_secrets_never_include_identity_requirements_or_progress(online):
    data = get(online)
    assert data["total"] == 80 and data["secret_locked"] == 12
    assert data["secret_unlocked"] == 0
    assert not any(item["secret"] for item in data["items"])
    import json
    serialized = json.dumps(data)
    for hidden in ("tiny_army", "Pequenos gigantes", "Poison Spider", "dragon_lineage", "Sangue de drag"):
        assert hidden not in serialized
    seed_tiny_collection(online)
    assert not any(item["id"] == "secret_tiny_army" for item in get(online)["items"])


def test_secret_reveals_only_after_hunt_confirmation_and_relocks_after_correction(online):
    seed_tiny_collection(online)
    payload = {"text": "Killed Monsters:\n 1x poison spider"}
    for _ in range(2):
        preview = online.post("/characters/1/hunt-analyser/impact", headers=headers(), json=payload).json()
        assert not any(item.get("secret") for item in preview["badges"])
        assert get(online)["secret_unlocked"] == 0
    result = online.post("/characters/1/hunt-analyser/import", headers=headers(), json=payload)
    assert result.status_code == 200, result.text
    secrets = [item for item in result.json()["impact"]["badges"] if item.get("secret")]
    assert {item["id"] for item in secrets} == {"secret_tiny_army"}
    badge = next(item for item in get(online)["items"] if item["id"] == "secret_tiny_army")
    assert badge["unlocked"] and badge["title"] == "Pequenos gigantes" and "Poison Spider" in badge["label"]
    assert get(online)["secret_locked"] == 11
    assert get(online, "bob")["secret_unlocked"] == 0
    duplicate = online.post("/characters/1/hunt-analyser/impact", headers=headers(), json=payload).json()
    assert duplicate["badges"] == []
    online.patch("/characters/1/bestiary/104", headers=headers(), json={"kills": 4})
    assert not any(item["id"] == "secret_tiny_army" for item in get(online)["items"])


def test_secret_account_collections_are_shared_only_with_account_consent(online):
    private = online.post("/characters", headers=headers(), json={"name": "Private Collection", "guild_public":False}).json()["id"]
    seed_tiny_collection(online, split_character=private, final_kills=5)
    assert any(item["id"] == "secret_tiny_army" for item in get(online)["items"])
    online.patch("/online/characters/1/visibility", headers=headers(), json={"public": True})
    online.patch('/online/appearance', headers=headers(), json={"badges_public": True})
    public = online.get("/online/profiles/1", headers=headers("bob")).json()["badges"]
    assert any(item["id"] == "secret_tiny_army" for item in public["items"])
    for creature_id in (100, 101):
        online.patch(f"/characters/1/bestiary/{creature_id}", headers=headers(), json={"kills": 5})
    public = online.get("/online/profiles/1", headers=headers("bob")).json()["badges"]
    assert any(item["id"] == "secret_tiny_army" and item["secret"] for item in public["items"])
    assert all("percent" not in item and "current" not in item for item in public["items"])
    online.patch('/online/appearance', headers=headers(), json={"badges_public": False})
    assert online.get("/online/profiles/1", headers=headers("bob")).json()["badges"] == {"shared": False}


def test_new_metrics_use_unique_species_classes_and_best_boss_progress(online):
    second = online.post("/characters", headers=headers(), json={"name": "Duplicate Metrics"}).json()["id"]
    for session in app.dependency_overrides[get_session]():
        for key, kind in enumerate(("Aquatic", "Bird", "Demon"), start=200):
            session.add(Creature(id=key, name=f"Metric Creature {key}", bestiary_class=kind,
                                 kills_required=10, charm_points=50))
        session.commit()
        for cid in (1, second):
            for key in (200, 201, 202):
                session.add(BestiaryProgress(character_id=cid, creature_id=key, kills=999))
            session.add(BosstiaryProgress(character_id=cid, boss_id=1, kills=1000))
        session.commit()
    data = get(online)
    assert data["metrics"]["classes"] == 3 and data["metrics"]["explored"] == 3
    assert data["metrics"]["charm"] == 150 and data["metrics"]["boss_points"] == 100
    unlocked = {item["id"] for item in data["items"] if item["unlocked"]}
    assert {"classes_3", "charm_100", "boss_points_100"} <= unlocked
    assert "secret_closed_chapter" not in unlocked  # one-entry fixture classes are not full-class achievements


def test_all_secrets_can_be_revealed_and_incomplete_requirements_stay_absent():
    from app.services.achievements import _secret_badges, SECRET_BADGE_TOTAL
    names = {"rat", "cave rat", "bug", "spider", "poison spider",
        "dragon", "dragon hatchling", "dragon lord", "dragon lord hatchling", "frost dragon", "frost dragon hatchling",
        "werewolf", "werebear", "wereboar", "werebadger", "werefox",
        "fire elemental", "water elemental", "earth elemental", "energy elemental",
        "acolyte of darkness", "bane of light", "bride of night", "doomsday cultist", "duskbringer", "herald of gloom", "midnight spawn", "midnight warrior", "nightslayer", "shadow hound"}
    completed = set(range(30))
    metrics = {"completed": 30, "bosses": 5, "echo": 10}
    revealed = _secret_badges(names, completed, set(range(10)), metrics, {"test class": set(range(5)), **{f"class {i}": {i+5} for i in range(7)}}, set(range(30)), {"travelling-trader", "postman", "djinn-blue", "threatened-dreams"})
    assert len(revealed) == SECRET_BADGE_TOTAL == 12
    assert len({item["id"] for item in revealed}) == 12
    assert all(item["secret"] and item["unlocked"] for item in revealed)
    assert _secret_badges(set(), set(), set(), {"completed": 0, "bosses": 0, "echo": 0}, {}, set(), set()) == []
