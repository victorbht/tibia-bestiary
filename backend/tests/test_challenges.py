from datetime import datetime, timedelta, timezone
import json

from sqlmodel import select
from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import CommunityChallenge, ProgressChange, Creature


def create(client, metric="valid_kills"):
    result = client.post("/online/challenges", headers=headers(), json={"title": "Dragon race", "metric": metric, "duration_hours": 24, "creature_ids": [1]})
    assert result.status_code == 200, result.text
    return result.json()["id"]


def join(client, challenge, who="alice", character=1):
    client.patch(f"/online/characters/{character}/visibility", headers=headers(who), json={"public": True})
    return client.post(f"/online/challenges/{challenge}/join", headers=headers(who), json={"character_id": character})


def detail(client, challenge):
    return client.get(f"/online/challenges/{challenge}", headers=headers()).json()


def test_challenge_scores_only_after_join_and_caps_valid_kills(online):
    online.patch("/characters/1/bestiary/1", headers=headers(), json={"kills": 990})
    race = create(online)
    assert join(online, race).status_code == 200
    assert detail(online, race)["leaderboard"][0]["score"] == 0
    online.patch("/characters/1/bestiary/1", headers=headers(), json={"kills": 1020})
    leader = detail(online, race)["leaderboard"][0]
    assert (leader["score"], leader["manual_delta"]) == (10, 10)
    event = online.get("/characters/1/changes", headers=headers()).json()["items"][0]["id"]
    assert online.post(f"/characters/1/changes/{event}/undo", headers=headers()).status_code == 200
    assert detail(online, race)["leaderboard"][0]["score"] == 0


def test_challenge_total_kills_privacy_ties_and_ownership(online):
    race = create(online, "total_kills")
    assert online.post(f"/online/challenges/{race}/join", headers=headers(), json={"character_id": 2}).status_code == 404
    assert online.post(f"/online/challenges/{race}/join", headers=headers(), json={"character_id": 1}).status_code == 409
    assert join(online, race).status_code == 200
    assert join(online, race).status_code == 409
    assert join(online, race, "bob", 2).status_code == 200
    for who, char in (("alice", 1), ("bob", 2)):
        online.patch(f"/characters/{char}/bestiary/1", headers=headers(who), json={"kills": 1500})
    assert [(r["rank"], r["score"]) for r in detail(online, race)["leaderboard"]] == [(1, 1500), (1, 1500)]
    online.patch("/online/characters/2/visibility", headers=headers("bob"), json={"public": False})
    assert [r["name"] for r in detail(online, race)["leaderboard"]] == ["Alice Char"]
    assert online.get(f"/online/challenges/{race}", headers=headers("bob")).json()["my_hidden"] is True
    assert online.post(f"/online/challenges/{race}/cancel", headers=headers("bob")).status_code == 403
    assert online.post(f"/online/challenges/{race}/cancel", headers=headers()).status_code == 200
    assert detail(online, race)["status"] == "cancelled"


def test_challenge_deadline_and_baseline_exclusion(online):
    race = create(online)
    assert join(online, race).status_code == 200
    sessions = app.dependency_overrides[get_session]
    for session in sessions():
        session.add(ProgressChange(character_id=1, kind="baseline", title="Offline", changes_json=json.dumps([{"kind":"bestiary","key":1,"before":None,"after":{"kills":500}}])))
        session.commit()
    assert detail(online, race)["leaderboard"][0]["score"] == 0
    for session in sessions():
        row = session.get(CommunityChallenge, race)
        row.ends_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        session.add(row); session.commit()
    online.patch("/characters/1/bestiary/1", headers=headers(), json={"kills": 200})
    assert detail(online, race)["leaderboard"][0]["score"] == 0
    assert join(online, race, "bob", 2).status_code == 409
    assert detail(online, race)["status"] == "ended"


def test_challenge_validation_and_character_deletion(online):
    assert online.get("/online/challenges").status_code == 401
    for ids in ([], [999]):
        assert online.post("/online/challenges", headers=headers(), json={"title":"Race","metric":"valid_kills","duration_hours":24,"creature_ids":ids}).status_code == 422
    race = create(online)
    assert join(online, race).status_code == 200
    assert online.delete("/characters/1", headers=headers()).status_code == 200
    assert detail(online, race)["leaderboard"] == []


def test_selected_creatures_and_frozen_caps_cannot_multiply_score(online):
    online.patch("/characters/1/bestiary/1", headers=headers(), json={"kills": 990})
    race = create(online)
    join(online, race)
    for session in app.dependency_overrides[get_session]():
        session.add(Creature(id=2, name="Crocodile", kills_required=500))
        dragon = session.get(Creature, 1)
        dragon.kills_required = 2000
        session.add(dragon); session.commit()
    online.patch("/characters/1/bestiary/2", headers=headers(), json={"kills": 400})
    assert detail(online, race)["leaderboard"][0]["score"] == 0
    for kills, expected in ((1100, 10), (1200, 10), (990, 0), (1100, 10)):
        online.patch("/characters/1/bestiary/1", headers=headers(), json={"kills": kills})
        assert detail(online, race)["leaderboard"][0]["score"] == expected
