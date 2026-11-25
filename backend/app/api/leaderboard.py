from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, Query, Request
from sqlmodel import Session, select

from app.api.online import require_online
from app.database import get_session
from app.models import BestiaryProgress, BosstiaryProgress, Character, Creature, Boss
from app.services.bestiary_service import echo_warden_points
from app.services.bosstiary_service import boss_points_earned

router = APIRouter(prefix="/online/leaderboard", tags=["community"])
Metric = Literal["charm_points", "completed", "valid_kills", "echo_wardens", "echo_points", "boss_points", "bosses_completed"]


@router.get("")
def leaderboard(request: Request, metric: Metric = "charm_points", world: str = Query("", max_length=100),
                q: str = Query("", max_length=100), page: int = Query(1, ge=1),
                page_size: Literal["25", "50"] = "25", session: Session = Depends(get_session)):
    require_online()
    size = int(page_size)
    public = session.exec(select(Character).where(Character.guild_public == True, Character.owner_id != None)).all()
    worlds = sorted({c.world for c in public if c.world}, key=str.casefold)
    characters = [c for c in public if not world or (c.world or "").casefold() == world.casefold()]
    rows = {c.id: {"character_id": c.id, "name": c.name, "world": c.world, "level": c.level, "vocation": c.vocation,
        "mine": c.owner_id == request.state.owner_id, "base_charm_points": 0, "charm_points": 0,
        "completed": 0, "valid_kills": 0, "echo_wardens": 0, "echo_points": 0, "boss_points": 0, "bosses_completed": 0} for c in characters}
    # Batch public progress only; no account totals or private characters enter this calculation.
    if rows:
        progress = session.exec(select(BestiaryProgress, Creature).join(Creature, Creature.id == BestiaryProgress.creature_id)
            .join(Character, Character.id == BestiaryProgress.character_id)
            .where(Character.guild_public == True, Character.owner_id != None, Character.id.in_(rows))).all()
        for entry, creature in progress:
            row = rows[entry.character_id]
            completed = creature.kills_required > 0 and entry.kills >= creature.kills_required
            row["completed"] += int(completed)
            row["valid_kills"] += min(max(entry.kills, 0), max(creature.kills_required, 0))
            row["base_charm_points"] += creature.charm_points if completed else 0
            row["echo_wardens"] += int(entry.echo_warden_completed)
            row["echo_points"] += echo_warden_points(creature) if entry.echo_warden_completed else 0
        progress = session.exec(select(BosstiaryProgress, Boss).join(Boss, Boss.id == BosstiaryProgress.boss_id)
            .join(Character, Character.id == BosstiaryProgress.character_id)
            .where(Character.guild_public == True, Character.owner_id != None, Character.id.in_(rows))).all()
        for entry, boss in progress:
            row = rows[entry.character_id]
            row["boss_points"] += boss_points_earned(entry.kills, boss)
            row["bosses_completed"] += int(boss.stage_3_kills > 0 and entry.kills >= boss.stage_3_kills)
    for row in rows.values():
        row["charm_points"] = row["base_charm_points"] + row["echo_points"]
        row["score"] = row[metric]
    ordered = sorted(rows.values(), key=lambda row: (-row["score"], row["name"].casefold(), row["character_id"]))
    for index, row in enumerate(ordered):
        row["rank"] = index + 1 if index == 0 or row["score"] != ordered[index - 1]["score"] else ordered[index - 1]["rank"]
    # Search preserves ranking positions within the selected world, including ties.
    matching = [row for row in ordered if q.strip().casefold() in row["name"].casefold()]
    pages = max(1, (len(matching) + size - 1) // size)
    current = min(page, pages)
    private = session.exec(select(Character.id).where(Character.owner_id == request.state.owner_id, Character.guild_public == False).limit(1)).first()
    return {"metric": metric, "world": world, "worlds": worlds, "total": len(ordered), "matching": len(matching),
        "top_score": ordered[0]["score"] if ordered else 0,
        "page": current, "pages": pages, "page_size": size, "items": matching[(current-1)*size:current*size],
        "my_positions": [row for row in ordered if row["mine"]], "has_private_characters": private is not None,
        "updated_at": datetime.now(timezone.utc).isoformat()}
