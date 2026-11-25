from sqlmodel import Session, select

from app.models import BestiaryProgress, Character, Creature, HuntObjective
from app.services.bestiary_service import build_bestiary_rows
from app.services.hunt_planner import suggest_hunt_spots


def objective_ids(session: Session, character_id: int) -> list[int]:
    return list(session.exec(select(HuntObjective.creature_id).where(HuntObjective.character_id == character_id)
        .order_by(HuntObjective.created_at, HuntObjective.creature_id)).all())


def build_objectives(session: Session, character_id: int) -> dict:
    character = session.get(Character, character_id)
    ids = objective_ids(session, character_id)
    if not ids:
        return {"items": [], "spots": [], "summary": {"saved": 0, "active": 0, "completed": 0,
            "remaining_kills": 0, "charm_points": 0, "without_spots": 0}}
    progress = {row["creature_id"]: row for row in build_bestiary_rows(session, character_id)}
    items = [dict(progress[creature_id]) for creature_id in ids if creature_id in progress]
    active_ids = {row["creature_id"] for row in items if row["remaining_kills"] > 0}
    creatures = session.exec(select(Creature)).all()
    progress_rows = session.exec(select(BestiaryProgress).where(BestiaryProgress.character_id == character_id)).all()
    spots = {}
    coverage = set()
    for creature_id in active_ids:
        plan = suggest_hunt_spots(session, character.id, creature_id, creatures_data=creatures, progress_data=progress_rows)
        for spot in plan["suggestions"] if plan else []:
            if spot["slug"] in spots:
                continue
            targets = [row for row in spot["creatures"] if row["creature_id"] in active_ids]
            coverage.update(row["creature_id"] for row in targets)
            spots[spot["slug"]] = {**spot,
                "creatures": [{**row, "is_objective": row["creature_id"] in active_ids} for row in spot["creatures"]],
                "objective_creatures_count": len(targets),
                "objective_density_score": sum(row["density_weight"] for row in targets),
                "objective_charm_points": sum(row["charm_points"] for row in targets),
                "objective_remaining_kills": sum(row["remaining_kills"] for row in targets)}
    for item in items:
        item["has_spots"] = item["creature_id"] in coverage
    ordered = sorted(spots.values(), key=lambda row: (-row["objective_creatures_count"], -row["objective_charm_points"], -row["objective_density_score"], -row["useful_charm_points"], row["name"]))
    return {"items": items, "spots": ordered[:20], "summary": {
        "saved": len(items), "active": len(active_ids), "completed": sum(row["completed"] for row in items),
        "remaining_kills": sum(row["remaining_kills"] for row in items),
        "charm_points": sum(row["charm_points"] for row in items if row["creature_id"] in active_ids),
        "without_spots": len(active_ids - coverage)}}
