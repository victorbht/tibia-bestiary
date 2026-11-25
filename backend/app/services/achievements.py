"""Private account achievements derived from current progress, deduplicated by species."""
from sqlmodel import Session, select

from app.models import BestiaryProgress, BosstiaryProgress, Character, Creature, Boss, HuntImport


TRACKS = (
    ("valid_kills", "Rastreador", "Kills válidas", (1000, 10000, 100000, 1000000)),
    ("completed", "Mestre do Bestiary", "Espécies completas", (1, 10, 50, 100, 250)),
    ("echo", "Guardião dos ecos", "Echo Wardens únicos", (1, 5, 25, 100)),
    ("bosses", "Caçador de bosses", "Bosses completos", (1, 5, 25, 50)),
    ("hunts", "Diário de caça", "Hunts registradas", (1, 10, 50, 100)),
)
TIERS = ("Bronze", "Prata", "Ouro", "Platina", "Diamante")


def build_achievements(session: Session, owner: str, character_id: int | None = None,
                       projection: dict | None = None, additional_hunt_hash: str | None = None):
    scope = [Character.owner_id == owner]
    if character_id is not None:
        scope.append(Character.id == character_id)
    best = {}
    completed = set()
    echoes = set()
    rows = session.exec(select(BestiaryProgress, Creature).join(Creature, Creature.id == BestiaryProgress.creature_id)
        .join(Character, Character.id == BestiaryProgress.character_id).where(*scope)).all()
    states = {(p.character_id, p.creature_id): (p.kills, p.echo_warden_completed, c) for p, c in rows}
    if projection:
        allowed = set(session.exec(select(Character.id).where(*scope)).all())
        catalogs = {c.id:c for c in session.exec(select(Creature).where(Creature.id.in_(projection.get("bestiary", {})))).all()}
        cid = projection["character_id"]
        if cid in allowed:
            for key, kills in projection.get("bestiary", {}).items():
                if key in catalogs:
                    old = states.get((cid, key))
                    states[(cid, key)] = (kills, old[1] if old else False, catalogs[key])
    for kills, echo, creature in states.values():
        cap = max(0, creature.kills_required)
        best[creature.id] = max(best.get(creature.id, 0), min(max(0, kills), cap))
        if cap and kills >= cap:
            completed.add(creature.id)
        if echo:
            echoes.add(creature.id)
    bosses = set()
    rows = session.exec(select(BosstiaryProgress, Boss).join(Boss, Boss.id == BosstiaryProgress.boss_id)
        .join(Character, Character.id == BosstiaryProgress.character_id).where(*scope)).all()
    boss_states = {(p.character_id, p.boss_id):(p.kills,b) for p,b in rows}
    if projection and projection["character_id"] in allowed:
        catalogs = {b.id:b for b in session.exec(select(Boss).where(Boss.id.in_(projection.get("bosstiary", {})))).all()}
        for key, kills in projection.get("bosstiary", {}).items():
            if key in catalogs:
                boss_states[(projection["character_id"],key)] = (kills,catalogs[key])
    for kills, boss in boss_states.values():
        if boss.stage_3_kills > 0 and kills >= boss.stage_3_kills:
            bosses.add(boss.id)
    hunts = set(session.exec(select(HuntImport.content_hash).join(Character, Character.id == HuntImport.character_id)
        .where(*scope)).all())
    if additional_hunt_hash:
        hunts.add(additional_hunt_hash)
    metrics = {"valid_kills": sum(best.values()), "completed": len(completed), "echo": len(echoes), "bosses": len(bosses), "hunts": len(hunts)}
    items = []
    for family, title, label, thresholds in TRACKS:
        for index, target in enumerate(thresholds):
            current = metrics[family]
            items.append({"id": f"{family}_{target}", "family": family, "title": title,
                "tier": TIERS[index], "level": index + 1, "label": label, "target": target, "current": current,
                "unlocked": current >= target, "percent": round(min(current / target, 1) * 100, 2)})
    return {"items": items, "metrics": metrics, "unlocked": sum(item["unlocked"] for item in items), "total": len(items)}


def public_badges(session: Session, character: Character):
    if not character.guild_public or not character.badges_public:
        return {"shared": False}
    data = build_achievements(session, character.owner_id, character.id)
    fields = ("id", "family", "title", "tier", "level", "label", "target")
    items = [{key: item[key] for key in fields} for item in data["items"] if item["unlocked"]]
    return {"shared": True, "items": items, "unlocked": len(items), "total": data["total"]}
