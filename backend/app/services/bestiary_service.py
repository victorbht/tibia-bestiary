from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models import BestiaryProgress, BestiaryUpdate, Creature
from app.services.event_creatures import creature_events

ECHO_WARDEN_POINTS_BY_DIFFICULTY = {
    "harmless": 1, "trivial": 2, "easy": 5, "medium": 10, "hard": 15, "challenging": 30,
}


def echo_warden_points(creature: Creature) -> int:
    difficulty = (creature.difficulty or "").strip().casefold()
    if difficulty in ECHO_WARDEN_POINTS_BY_DIFFICULTY:
        return ECHO_WARDEN_POINTS_BY_DIFFICULTY[difficulty]
    # Older offline catalogs may omit difficulty. Very rare creatures use 5 kills
    # regardless of difficulty, so resolve those by their base Charm reward.
    if creature.kills_required == 5:
        return {5: 1, 10: 2, 30: 5, 50: 10, 100: 15, 200: 30}.get(creature.charm_points, 0)
    return {25: 1, 250: 2, 500: 5, 1000: 10, 2500: 15, 5000: 30}.get(creature.kills_required, 0)


def animus_xp_bonus(masteries: int) -> float:
    """Bonus applies only to mastered creatures, independent of Bestiary kills.

    CipSoft: tibia.com/news/?id=7944&subtopic=newsarchive
    """
    return round(2 + min(max(masteries, 0) // 10, 20) / 10, 1) if masteries > 0 else 0.0


def progress_metrics(kills: int, kills_required: int, stages: list[int] | None = None) -> dict:
    completed = kills_required > 0 and kills >= kills_required
    remaining = max(kills_required - kills, 0)
    progress_percent = min((kills / kills_required * 100), 100) if kills_required else 0
    current_stage = 0
    for index, stage_kills in enumerate(stages or [], start=1):
        if stage_kills > 0 and kills >= stage_kills:
            current_stage = index
    return {
        "completed": completed,
        "remaining_kills": remaining,
        "progress_percent": round(progress_percent, 2),
        "current_stage": current_stage,
    }


def creature_stages(creature: Creature) -> list[int]:
    values = [
        creature.stage_1_kills or 0,
        creature.stage_2_kills or 0,
        creature.stage_3_kills or creature.kills_required or 0,
    ]
    return [value for value in values if value > 0]


def get_or_create_progress(
    session: Session,
    character_id: int,
    creature_id: int,
) -> BestiaryProgress:
    progress = session.exec(
        select(BestiaryProgress).where(
            BestiaryProgress.character_id == character_id,
            BestiaryProgress.creature_id == creature_id,
        )
    ).first()
    if progress is not None:
        return progress

    progress = BestiaryProgress(character_id=character_id, creature_id=creature_id, kills=0)
    session.add(progress)
    return progress


def set_progress_absolute(
    session: Session,
    character_id: int,
    creature: Creature,
    kills: int,
    source: str,
    echo_warden_completed: bool | None = None,
    animus_mastery: bool | None = None,
) -> tuple[int, int]:
    progress = get_or_create_progress(session, character_id, creature.id)
    previous = progress.kills
    progress.kills = kills
    if echo_warden_completed is not None:
        progress.echo_warden_completed = echo_warden_completed
    if animus_mastery is not None:
        progress.animus_mastery = animus_mastery
    progress.updated_at = datetime.now(timezone.utc)

    session.add(
        BestiaryUpdate(
            character_id=character_id,
            creature_id=creature.id,
            previous_kills=previous,
            new_kills=kills,
            difference=kills - previous,
            source=source,
        )
    )
    return previous, kills


def add_progress_increment(
    session: Session,
    character_id: int,
    creature: Creature,
    added_kills: int,
    source: str,
) -> tuple[int, int]:
    progress = get_or_create_progress(session, character_id, creature.id)
    previous = progress.kills
    new_value = previous + added_kills
    progress.kills = new_value
    progress.updated_at = datetime.now(timezone.utc)

    session.add(
        BestiaryUpdate(
            character_id=character_id,
            creature_id=creature.id,
            previous_kills=previous,
            new_kills=new_value,
            difference=added_kills,
            source=source,
        )
    )
    return previous, new_value


def build_bestiary_rows(session: Session, character_id: int) -> list[dict]:
    creatures = session.exec(select(Creature).order_by(Creature.name)).all()
    progress_rows = session.exec(
        select(BestiaryProgress).where(BestiaryProgress.character_id == character_id)
    ).all()
    progress_by_creature = {row.creature_id: row for row in progress_rows}
    catalog_ids = {creature.id for creature in creatures}
    mastery_count = sum(bool(row.animus_mastery) for row in progress_rows if row.creature_id in catalog_ids)
    mastery_bonus = animus_xp_bonus(mastery_count)

    rows = []
    for creature in creatures:
        progress = progress_by_creature.get(creature.id)
        kills = progress.kills if progress else 0
        echo_warden_completed = progress.echo_warden_completed if progress else False
        stages = creature_stages(creature)
        metrics = progress_metrics(kills, creature.kills_required or 0, stages)
        base_charm_earned = creature.charm_points if metrics["completed"] else 0
        echo_warden_charm = echo_warden_points(creature) if echo_warden_completed else 0
        rows.append(
            {
                "creature_id": creature.id,
                "events": creature_events(creature.name),
                "name": creature.name,
                "bestiary_class": creature.bestiary_class,
                "difficulty": creature.difficulty,
                "image_url": creature.image_url,
                "kills": kills,
                "kills_required": creature.kills_required,
                "stage_1_kills": creature.stage_1_kills,
                "stage_2_kills": creature.stage_2_kills,
                "stage_3_kills": creature.stage_3_kills or creature.kills_required,
                "current_stage": metrics["current_stage"],
                "remaining_kills": metrics["remaining_kills"],
                "remaining": metrics["remaining_kills"],
                "progress_percent": metrics["progress_percent"],
                "charm_points": creature.charm_points,
                "base_charm_points_earned": base_charm_earned,
                "animus_mastery": bool(progress.animus_mastery) if progress else False,
                "animus_xp_bonus": mastery_bonus if progress and progress.animus_mastery else 0.0,
                "echo_warden_completed": echo_warden_completed,
                "echo_warden_charm_points": echo_warden_points(creature),
                "echo_warden_charm_points_earned": echo_warden_charm,
                "total_charm_points_earned": base_charm_earned + echo_warden_charm,
                "completed": metrics["completed"],
            }
        )
    return rows


def build_dashboard(session: Session, character_id: int) -> dict:
    rows = build_bestiary_rows(session, character_id)
    completed = [row for row in rows if row["completed"]]
    in_progress = [
        row for row in rows if row["kills"] > 0 and not row["completed"]
    ]
    not_started = [row for row in rows if row["kills"] == 0]

    priority = []
    for row in in_progress:
        charm_points = row["charm_points"] or 0
        if charm_points <= 0:
            continue
        priority.append(
            {
                "creature_id": row["creature_id"],
                "name": row["name"],
                "bestiary_class": row["bestiary_class"],
                "difficulty": row["difficulty"],
                "image_url": row["image_url"],
                "kills": row["kills"],
                "kills_required": row["kills_required"],
                "stage_1_kills": row["stage_1_kills"],
                "stage_2_kills": row["stage_2_kills"],
                "stage_3_kills": row["stage_3_kills"],
                "current_stage": row["current_stage"],
                "remaining_kills": row["remaining_kills"],
                "progress_percent": row["progress_percent"],
                "charm_points": charm_points,
                "echo_warden_completed": row["echo_warden_completed"],
                "echo_warden_charm_points": row["echo_warden_charm_points"],
                "total_charm_points_earned": row["total_charm_points_earned"],
                "kills_per_charm": round(row["remaining_kills"] / charm_points, 2),
            }
        )
    priority.sort(key=lambda item: item["kills_per_charm"])

    return {
        "character_id": character_id,
        "summary": {
            "total_creatures": len(rows),
            "completed": len(completed),
            "in_progress": len(in_progress),
            "not_started": len(not_started),
            "base_charm_points_earned": sum(row["base_charm_points_earned"] for row in rows),
            "charm_points_earned": sum(row["total_charm_points_earned"] for row in rows),
            "animus_masteries": sum(bool(row["animus_mastery"]) for row in rows),
            "animus_xp_bonus": animus_xp_bonus(sum(bool(row["animus_mastery"]) for row in rows)),
            "echo_warden_completed": sum(1 for row in rows if row["echo_warden_completed"]),
            "echo_warden_charm_points_earned": sum(row["echo_warden_charm_points_earned"] for row in rows),
        },
        "priority": priority[:10],
    }
