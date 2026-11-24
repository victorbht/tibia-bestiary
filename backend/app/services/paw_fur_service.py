from dataclasses import dataclass
from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models import Character, PawFurProgress

SOURCE_URL = "https://www.tibiawiki.com.br/wiki/Paw_and_Fur_-_Hunting_Elite_Quest"


@dataclass(frozen=True)
class PawFurTask:
    slug: str
    name: str
    creatures: tuple[str, ...]
    level_min: int
    level_max: int | None
    amount: int
    experience: int
    task_points: int
    boss: str | None = None
    location: str | None = None
    repeat_limit: int | None = 3


RANKS = (
    {"name": "Member", "task_points": 0, "level": 6, "experience": 0},
    {"name": "Huntsman", "task_points": 10, "level": 6, "experience": 5000},
    {"name": "Ranger", "task_points": 20, "level": 6, "experience": 8000},
    {"name": "Big Game Hunter", "task_points": 40, "level": 50, "experience": 10000},
    {"name": "Trophy Hunter", "task_points": 70, "level": 80, "experience": 15000},
    {"name": "Elite Hunter", "task_points": 100, "level": 130, "experience": 30000},
)


PAW_FUR_TASKS: tuple[PawFurTask, ...] = (
    PawFurTask("badger", "Badger", ("Badger",), 6, 49, 300, 500, 1),
    PawFurTask("carniphila", "Carniphila", ("Carniphila",), 6, 49, 150, 2500, 3, "Deathbine", "Tiquanda"),
    PawFurTask("crocodile", "Crocodile", ("Crocodile",), 6, 49, 300, 800, 1, "The Snapper", "Tiquanda"),
    PawFurTask("gargoyle", "Gargoyle", ("Gargoyle",), 6, 49, 200, 1500, 2),
    PawFurTask("gnarlhound", "Gnarlhound", ("Gnarlhound",), 6, 49, 300, 1000, 2),
    PawFurTask("mammoth", "Mammoth", ("Mammoth",), 6, 49, 300, 5000, 3, "The Bloodtusk", "Svargrond"),
    PawFurTask("primates", "Primatas", ("Kongra", "Sibang", "Merlkin"), 6, 49, 300, 1000, 2),
    PawFurTask("stone-golem", "Stone Golem", ("Stone Golem",), 6, 49, 200, 2000, 3),
    PawFurTask("tarantula", "Tarantula", ("Tarantula",), 6, 49, 300, 1500, 2, "Hide", "Tiquanda"),
    PawFurTask("terramite", "Terramite", ("Terramite",), 6, 49, 300, 2500, 2),
    PawFurTask("thornback-tortoise", "Thornback Tortoise", ("Thornback Tortoise",), 6, 49, 300, 1500, 2),
    PawFurTask("ancient-scarab", "Ancient Scarab", ("Ancient Scarab",), 50, 79, 250, 15000, 2, "Fleshcrawler", "Daramian Scarab Caves"),
    PawFurTask("bonebeast", "Bonebeast", ("Bonebeast",), 50, 79, 300, 12000, 2, "Ribstride", "Omruc Tomb"),
    PawFurTask("crystal-spider", "Crystal Spider", ("Crystal Spider",), 50, 79, 300, 15000, 3, "The Bloodweb", "Svargrond"),
    PawFurTask("ice-golem", "Ice Golem", ("Ice Golem",), 50, 79, 300, 12000, 2, "Shardhead", "Svargrond"),
    PawFurTask("killer-caiman", "Killer Caiman", ("Killer Caiman",), 50, 79, 250, 10000, 2),
    PawFurTask("lancer-beetle", "Lancer Beetle", ("Lancer Beetle",), 50, 79, 300, 8000, 2),
    PawFurTask("mutated-rat", "Mutated Rat", ("Mutated Rat",), 50, 79, 400, 10000, 2, "Esmeralda", "Yalahar"),
    PawFurTask("mutated-tiger", "Mutated Tiger", ("Mutated Tiger",), 50, 79, 250, 12000, 3),
    PawFurTask("quara-scouts", "Quara Scouts", ("Quara Constrictor Scout", "Quara Hydromancer Scout", "Quara Mantassin Scout", "Quara Pincher Scout", "Quara Predator Scout"), 50, 79, 400, 10000, 2),
    PawFurTask("wailing-widow", "Wailing Widow", ("Wailing Widow",), 50, 79, 400, 12000, 3),
    PawFurTask("wyvern", "Wyvern", ("Wyvern",), 50, 79, 300, 12000, 2),
    PawFurTask("brimstone-bug", "Brimstone Bug", ("Brimstone Bug",), 80, 129, 500, 15000, 3, "Sulphur Scuttler", "Zao"),
    PawFurTask("giant-spider", "Giant Spider", ("Giant Spider",), 80, 129, 500, 20000, 3, "The Old Widow", "Plains of Havoc"),
    PawFurTask("hellspawn", "Hellspawn", ("Hellspawn",), 80, 129, 600, 25000, 4, "Flameborn", "Yalahar"),
    PawFurTask("high-class-lizards", "High Class Lizards", ("Lizard High Guard", "Lizard Legionnaire", "Lizard Dragon Priest", "Lizard Zaogun"), 80, 129, 800, 30000, 3, "Fazzrah", "Zao"),
    PawFurTask("mutated-bat", "Mutated Bat", ("Mutated Bat",), 80, 129, 400, 20000, 2, "Bruise Payne", "Yalahar"),
    PawFurTask("nightmare", "Nightmare", ("Nightmare", "Nightmare Scion"), 80, 129, 400, 25000, 3, "Tormentor", "Svargrond"),
    PawFurTask("quaras", "Quaras", ("Quara Constrictor", "Quara Hydromancer", "Quara Mantassin", "Quara Pincher", "Quara Predator"), 80, 129, 600, 15000, 3, "Thul", "Calassa"),
    PawFurTask("stampor", "Stampor", ("Stampor",), 80, 129, 600, 20000, 3, "Tromphonyte", "Zao"),
    PawFurTask("werewolf", "Werewolf", ("Werewolf",), 80, 129, 300, 30000, 4, "Hemming", "Vengoth"),
    PawFurTask("behemoth", "Behemoth", ("Behemoth",), 130, None, 700, 30000, 4, "Stonecracker", "Cyclopolis", None),
    PawFurTask("destroyer", "Destroyer", ("Destroyer",), 130, None, 650, 30000, 4, "Bretzecutioner", "Svargrond", None),
    PawFurTask("drakens", "Drakens", ("Draken Warmaster", "Draken Spellweaver", "Draken Elite", "Draken Abomination"), 130, None, 900, 30000, 3, "Paiz the Pauperizer", "Zao", None),
    PawFurTask("ghastly-dragon", "Ghastly Dragon", ("Ghastly Dragon",), 130, None, 500, 30000, 5, "Ethershreck", "Zao", None),
    PawFurTask("hellhound", "Hellhound", ("Hellhound",), 130, None, 250, 40000, 5, "Kerberos", "Goroma", None),
    PawFurTask("hydra", "Hydra", ("Hydra",), 130, None, 650, 30000, 3, "The Many", "Chor", None),
    PawFurTask("medusa", "Medusa", ("Medusa",), 130, None, 500, 40000, 5, "Gorgo", "Banuta", None),
    PawFurTask("sea-serpents", "Sea Serpent & Young Sea Serpent", ("Sea Serpent", "Young Sea Serpent"), 130, None, 900, 30000, 5, "Leviathan", "Sea Serpent Area", None),
    PawFurTask("serpent-spawn", "Serpent Spawn", ("Serpent Spawn",), 130, None, 800, 30000, 4, "The Noxious Spawn", "Banuta", None),
    PawFurTask("undead-dragon", "Undead Dragon", ("Undead Dragon",), 130, None, 400, 50000, 6, "Zanakeph", "Zao", None),
)


def get_paw_fur_overview(session: Session, character_id: int) -> dict | None:
    character = session.get(Character, character_id)
    if character is None:
        return None

    progress_by_slug = {
        progress.task_slug: progress
        for progress in session.exec(
            select(PawFurProgress).where(PawFurProgress.character_id == character_id)
        ).all()
    }
    tasks = [_task_payload(task, progress_by_slug.get(task.slug), character.level) for task in PAW_FUR_TASKS]
    task_points = sum(task["earned_task_points"] for task in tasks)
    bosses_killed = sum(1 for task in tasks if task["boss_killed"])
    current_rank = _rank_for(task_points, character.level)
    next_rank = next((rank for rank in RANKS if rank["task_points"] > current_rank["task_points"]), None)

    return {
        "source": {"name": "TibiaWiki", "url": SOURCE_URL},
        "summary": {
            "task_points": task_points,
            "boss_points_note": "Boss Points dependem de regras do NPC e ainda devem ser controlados pelo Quest Log.",
            "current_rank": current_rank,
            "next_rank": next_rank,
            "completed_runs": sum(task["completed_runs"] for task in tasks),
            "bosses_killed": bosses_killed,
            "eligible_tasks": sum(1 for task in tasks if task["eligible"]),
            "active_tasks": sum(1 for task in tasks if task["active"]),
        },
        "tasks": tasks,
    }


def update_paw_fur_progress(
    session: Session,
    character_id: int,
    task_slug: str,
    *,
    kills: int | None = None,
    completed_runs: int | None = None,
    boss_killed: bool | None = None,
    active: bool | None = None,
) -> dict | None:
    from app.database import begin_character_write
    from app.services.progress_history import capture_state, record_change
    begin_character_write(session)
    before = capture_state(session, character_id)
    if session.get(Character, character_id) is None:
        return None
    task = next((item for item in PAW_FUR_TASKS if item.slug == task_slug), None)
    if task is None:
        return {"error": "task_not_found"}

    progress = session.exec(
        select(PawFurProgress).where(
            PawFurProgress.character_id == character_id,
            PawFurProgress.task_slug == task_slug,
        )
    ).first()
    if progress is None:
        progress = PawFurProgress(character_id=character_id, task_slug=task_slug)

    if kills is not None:
        progress.kills = kills
    if completed_runs is not None:
        progress.completed_runs = min(completed_runs, task.repeat_limit) if task.repeat_limit is not None else completed_runs
    if boss_killed is not None:
        progress.boss_killed = boss_killed
    if active is not None:
        progress.active = active
    progress.updated_at = datetime.now(timezone.utc)

    session.add(progress)
    record_change(session, character_id, before, "paw_fur", f"Ajuste da task {task.name}")
    session.commit()
    session.refresh(progress)
    return get_paw_fur_overview(session, character_id)


def active_paw_fur_matches(session: Session, character_id: int, killed_by_name: dict[str, int]) -> list[dict]:
    progress_by_slug = {
        progress.task_slug: progress
        for progress in session.exec(
            select(PawFurProgress).where(
                PawFurProgress.character_id == character_id,
                PawFurProgress.active == True,  # noqa: E712
            )
        ).all()
    }
    matches = []
    for task in PAW_FUR_TASKS:
        progress = progress_by_slug.get(task.slug)
        if progress is None:
            continue
        matched_creatures = []
        suggested_kills = 0
        for creature_name in task.creatures:
            kills = killed_by_name.get(_normalize_name(creature_name), 0)
            if kills <= 0:
                continue
            matched_creatures.append({"name": creature_name, "kills": kills})
            suggested_kills += kills
        if suggested_kills <= 0:
            continue

        remaining = max(task.amount - progress.kills, 0)
        applied_kills = min(suggested_kills, remaining)
        matches.append(
            {
                "task_slug": task.slug,
                "task_name": task.name,
                "amount": task.amount,
                "current_kills": progress.kills,
                "suggested_kills": suggested_kills,
                "applied_kills": applied_kills,
                "new_kills": progress.kills + applied_kills,
                "remaining_kills": max(task.amount - progress.kills - applied_kills, 0),
                "matched_creatures": matched_creatures,
            }
        )
    return matches


def apply_paw_fur_hunt_updates(session: Session, character_id: int, updates: list[dict]) -> list[dict] | None:
    if not updates:
        return []
    if session.get(Character, character_id) is None:
        return None

    results = []
    for update in updates:
        task_slug = str(update.get("task_slug", "")).strip()
        kills_to_add = int(update.get("kills", 0))
        if kills_to_add < 0:
            return None
        task = next((item for item in PAW_FUR_TASKS if item.slug == task_slug), None)
        if task is None:
            return None

        progress = session.exec(
            select(PawFurProgress).where(
                PawFurProgress.character_id == character_id,
                PawFurProgress.task_slug == task_slug,
            )
        ).first()
        if progress is None:
            progress = PawFurProgress(character_id=character_id, task_slug=task_slug, active=True)

        previous = progress.kills
        new_kills = min(previous + kills_to_add, task.amount)
        progress.kills = new_kills
        progress.updated_at = datetime.now(timezone.utc)
        session.add(progress)
        results.append(
            {
                "task_slug": task.slug,
                "task_name": task.name,
                "previous_kills": previous,
                "added_kills": new_kills - previous,
                "new_kills": new_kills,
                "amount": task.amount,
            }
        )
    return results


def _task_payload(task: PawFurTask, progress: PawFurProgress | None, character_level: int) -> dict:
    kills = progress.kills if progress else 0
    completed_runs = progress.completed_runs if progress else 0
    remaining = max(task.amount - kills, 0)
    return {
        "slug": task.slug,
        "name": task.name,
        "creatures": list(task.creatures),
        "level_min": task.level_min,
        "level_max": task.level_max,
        "level_range": f"{task.level_min}+" if task.level_max is None else f"{task.level_min}-{task.level_max}",
        "amount": task.amount,
        "experience": task.experience,
        "task_points": task.task_points,
        "earned_task_points": completed_runs * task.task_points,
        "boss": task.boss,
        "location": task.location,
        "repeat_limit": task.repeat_limit,
        "kills": kills,
        "remaining_kills": remaining,
        "progress_percent": round((min(kills, task.amount) / task.amount) * 100, 2),
        "completed_runs": completed_runs,
        "boss_killed": progress.boss_killed if progress else False,
        "active": progress.active if progress else False,
        "eligible": character_level >= task.level_min and (task.level_max is None or character_level <= task.level_max),
        "source_url": SOURCE_URL,
    }


def _rank_for(task_points: int, character_level: int) -> dict:
    eligible = [rank for rank in RANKS if task_points >= rank["task_points"] and character_level >= rank["level"]]
    return eligible[-1] if eligible else RANKS[0]


def _normalize_name(value: str) -> str:
    return " ".join(value.lower().strip().split())
