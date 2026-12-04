"""Read-only projections using the same adjustment and overlap pipeline as import."""
import json
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlmodel import Session, select
from app.models import Character, Creature, Boss, BestiaryProgress, BosstiaryProgress, CommunityChallenge, ChallengeParticipant
from app.services.achievements import build_achievements
from app.services.bosstiary_service import boss_points_earned
from app.services.hunt_analyser import parse_hunt_analyser
from app.services.hunt_service import apply_hunt_kill_adjustments, build_differential_hunt_text, content_hash, is_duplicate_import, normalize_name


def hunt_impact(session: Session, character_id: int, text: str, adjustments: list[dict], *, reveal_secrets: bool = False) -> dict:
    character = session.get(Character, character_id)
    if character is None:
        raise HTTPException(404, "Personagem não encontrado.")
    differential = build_differential_hunt_text(session, character_id, text)
    effective_text = differential["text"] if differential else text
    adjusted = apply_hunt_kill_adjustments(session, effective_text, adjustments)
    if adjusted is None:
        raise HTTPException(400, "Ajuste de kills inválido.")
    effective = adjusted
    fingerprint = content_hash(effective)
    duplicate = bool(differential and differential["metadata"]["fully_imported"]) or is_duplicate_import(session, character_id, fingerprint)
    creatures = {normalize_name(c.name):c for c in session.exec(select(Creature)).all()}
    bosses = {normalize_name(b.name):b for b in session.exec(select(Boss)).all()}
    current = {p.creature_id:p.kills for p in session.exec(select(BestiaryProgress).where(BestiaryProgress.character_id == character_id)).all()}
    boss_current = {p.boss_id:p.kills for p in session.exec(select(BosstiaryProgress).where(BosstiaryProgress.character_id == character_id)).all()}
    added = {}
    for kill in parse_hunt_analyser(effective):
        key = normalize_name(kill.name)
        added[key] = added.get(key, 0) + kill.kills
    changes = []
    projection = {"character_id":character_id,"bestiary":{},"bosstiary":{}}
    for key, amount in added.items():
        c = creatures.get(key)
        b = bosses.get(key) if c is None else None
        if not c and not b:
            continue
        target = c or b
        kind = "bestiary" if c else "bosstiary"
        previous = (current if c else boss_current).get(target.id, 0)
        after = previous + (amount if not duplicate else 0)
        required = c.kills_required if c else b.stage_3_kills
        valid = max(0, min(after, required) - min(previous, required)) if required > 0 else 0
        points = (c.charm_points if previous < required <= after else 0) if c else boss_points_earned(after,b) - boss_points_earned(previous,b)
        changes.append({"id":target.id,"name":target.name,"catalog":kind,"before":previous,"after":after,"added":after-previous,"required":required,
            "valid_kills":valid,"points":points,"newly_completed":bool(required > 0 and previous < required <= after)})
        projection[kind][target.id] = after
    badges = []
    if character.owner_id and not duplicate:
        projection["hunt_valid_kills"] = sum(c["valid_kills"] for c in changes if c["catalog"] == "bestiary")
        before = build_achievements(session, character.owner_id)
        after = build_achievements(session, character.owner_id, projection=projection, additional_hunt_hash=fingerprint)
        unlocked = {item["id"] for item in before["items"] if item["unlocked"]}
        badges = [item for item in after["items"] if item["unlocked"] and item["id"] not in unlocked
                  and (reveal_secrets or not item.get("secret"))]
    challenges = []
    if character.owner_id and not duplicate:
        from app.api.challenges import build_challenge_detail
        rows = session.exec(select(CommunityChallenge).join(ChallengeParticipant, ChallengeParticipant.challenge_id == CommunityChallenge.id)
            .where(ChallengeParticipant.character_id == character_id, CommunityChallenge.cancelled == False,
                   CommunityChallenge.ends_at > datetime.now(timezone.utc))).all()
        for challenge in rows:
            targets = {c["id"]:c for c in json.loads(challenge.creatures_json)}
            relevant = [c for c in changes if c["catalog"] == "bestiary" and c["id"] in targets and c["added"]]
            if not relevant:
                continue
            detail = build_challenge_detail(challenge.id, character.owner_id, session)
            own = next((p for p in detail["leaderboard"] if p["mine"]), None)
            entry = {"id":challenge.id,"title":challenge.title,"metric":challenge.metric,"target":challenge.target_kills,"hidden":own is None}
            if own:
                delta = sum(c["added"] if challenge.metric == "total_kills" else min(c["after"],targets[c["id"]]["required"]) - min(c["before"],targets[c["id"]]["required"]) for c in relevant)
                balance = sum(c["kills"] for c in own["creatures"])
                score = max(0, balance + delta)
                entry.update(before=own["score"],after=score,added=score-own["score"])
            challenges.append(entry)
    return {"duplicate":duplicate,"changes":changes,"badges":badges,"challenges":challenges,
        "valid_kills":sum(c["valid_kills"] for c in changes if c["catalog"] == "bestiary"),
        "charm_points":sum(c["points"] for c in changes if c["catalog"] == "bestiary"),
        "boss_points":sum(c["points"] for c in changes if c["catalog"] == "bosstiary"),
        "completed":sum(c["newly_completed"] for c in changes if c["catalog"] == "bestiary")}


def confirm_challenge_impact(session, character_id, impact):
    from app.api.challenges import build_challenge_detail
    character = session.get(Character, character_id)
    for entry in impact["challenges"]:
        detail = build_challenge_detail(entry["id"], character.owner_id, session)
        own = next((p for p in detail["leaderboard"] if p["mine"]), None)
        if own and not entry["hidden"]:
            entry["after"] = own["score"]
            entry["added"] = own["score"] - entry["before"]
    return impact
