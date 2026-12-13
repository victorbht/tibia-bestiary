"""Private account achievements derived from current progress, deduplicated by species."""
from sqlmodel import Session, select

from app.models import BestiaryProgress, BosstiaryProgress, Character, Creature, Boss, HuntImport, QuestProgress
from app.services.bosstiary_service import boss_points_earned
from app.services.quest_access import effective_progress
from app.services.quest_catalog import BY_SLUG


TRACKS = (
    ("market_quotes", "Pulso do mercado", "Contribuições comunitárias de itens conhecidos; cada item conta uma vez por dia de registro", (1, 10, 50, 100)),
    ("market_days", "Pregão aberto", "Dias diferentes com contribuições ao mercado, pelo horário de registro em Brasília", (3, 7, 30)),
    ("market_assets", "Carteira diversificada", "Itens conhecidos diferentes com ofertas compartilhadas", (5, 25, 100)),
    ("valid_kills", "Rastreador", "Kills válidas", (1000, 10000, 100000, 1000000)),
    ("completed", "Mestre do Bestiary", "Espécies completas", (1, 10, 50, 100, 250)),
    ("echo", "Guardião dos ecos", "Echo Wardens únicos", (1, 5, 25, 100)),
    ("bosses", "Caçador de bosses", "Bosses completos", (1, 5, 25, 50)),
    ("hunts", "Diário de caça", "Hunts registradas", (1, 10, 50, 100)),
    ("explored", "Desbravador", "Espécies com kills válidas", (25, 100, 300, 600)),
    ("classes", "Além das fronteiras", "Classes com espécies completas", (3, 8, 15)),
    ("charm", "Colecionador de charms", "Charm Points base de espécies únicas", (100, 1000, 5000, 10000)),
    ("boss_points", "Mestre do Bosstiary", "Boss Points de bosses únicos", (100, 500, 2000)),
    ("animus", "Domínio das almas", "Espécies únicas com Animus Mastery", (1, 10, 50, 100, 200)),
    ("accesses", "Chaveiro de Tibia", "Marcos únicos do checklist liberados", (1, 10, 25, 75, 150)),
    ("quests", "Cronista de aventuras", "Quests únicas concluídas no checklist", (1, 5, 10, 25, 40)),
    ("streak", "Chama constante", "Dias consecutivos batendo a meta de kills válidas no mesmo personagem", (3, 7, 14, 30, 100)),
)
TIERS = ("Bronze", "Prata", "Ouro", "Platina", "Diamante")
SECRET_BADGE_TOTAL = 12
STREAK_TITLES = {3: "Primeira faísca", 7: "Chama da semana", 14: "Fogo persistente", 30: "Guardião da chama", 100: "Chama centenária"}


def _secret_badges(completed_names: set[str], completed: set[int], echoes: set[int],
                   metrics: dict, classes: dict[str, set[int]], animus: set[int], quests: set[str]) -> list[dict]:
    # Definitions remain server-side. Locked secrets are never serialized.
    collections = (
        ("tiny_army", "Pequenos gigantes", "Complete Rat, Cave Rat, Bug, Spider e Poison Spider.",
         {"rat", "cave rat", "bug", "spider", "poison spider"}, 3),
        ("dragon_lineage", "Sangue de dragão", "Complete Dragon, Dragon Hatchling, Dragon Lord, Dragon Lord Hatchling, Frost Dragon e Frost Dragon Hatchling.",
         {"dragon", "dragon hatchling", "dragon lord", "dragon lord hatchling", "frost dragon", "frost dragon hatchling"}, 4),
        ("moon_pack", "Sob a lua cheia", "Complete Werewolf, Werebear, Wereboar, Werebadger e Werefox.",
         {"werewolf", "werebear", "wereboar", "werebadger", "werefox"}, 4),
        ("elemental_balance", "Equilíbrio elemental", "Complete Fire Elemental, Water Elemental, Earth Elemental e Energy Elemental.",
         {"fire elemental", "water elemental", "earth elemental", "energy elemental"}, 3),
        ("lightbearer", "Luz contra as trevas", "Complete as dez espécies dos basins do evento Lightbearer.",
         {"acolyte of darkness", "bane of light", "bride of night", "doomsday cultist", "duskbringer", "herald of gloom", "midnight spawn", "midnight warrior", "nightslayer", "shadow hound"}, 5),
    )
    rules = [(key, title, label, species <= completed_names, level) for key, title, label, species, level in collections]
    rules += [
        ("souls_and_echoes", "Ressonância perfeita", "Complete o Bestiary, registre Echo Warden e Animus Mastery de dez espécies distintas.", len(completed & echoes & animus) >= 10, 5),
        ("soul_frontiers", "Almas sem fronteiras", "Registre Animus Mastery em pelo menos oito classes distintas do Bestiary.", sum(bool(ids & animus) for ids in classes.values()) >= 8, 4),
        ("trading_passport", "Passaporte do mercador", "Conclua The Travelling Trader, The Postman Missions e uma das facções de The Djinn War no checklist.", {"travelling-trader", "postman"} <= quests and bool(quests & {"djinn-blue", "djinn-green"}), 4),
        ("dream_doors", "Portas de um sonho", "Conclua todos os marcos cadastrados de Threatened Dreams, incluindo Feyrist e Candia, e confirme a quest como concluída.", "threatened-dreams" in quests, 5),
        ("beyond_the_record", "Além do registro", "Complete o bestiário e registre o Echo Warden de dez espécies distintas.", len(completed & echoes) >= 10, 4),
        ("three_paths", "Três caminhos, uma jornada", "Complete 25 espécies, cinco bosses e registre cinco Echo Wardens únicos.", metrics["completed"] >= 25 and metrics["bosses"] >= 5 and metrics["echo"] >= 5, 5),
        ("closed_chapter", "Uma página encerrada", "Complete todas as espécies de uma classe do catálogo que tenha pelo menos cinco criaturas.", any(len(ids) >= 5 and ids <= completed for ids in classes.values()), 5),
    ]
    return [{"id": f"secret_{key}", "family": "secret", "title": title, "tier": "Especial",
             "level": level, "label": label, "target": 1, "current": 1, "unlocked": True,
             "percent": 100, "secret": True} for key, title, label, unlocked, level in rules if unlocked]


def build_achievements(session: Session, owner: str, character_id: int | None = None,
                       projection: dict | None = None, additional_hunt_hash: str | None = None):
    scope = [Character.owner_id == owner]
    if character_id is not None:
        scope.append(Character.id == character_id)
    catalogue = {c.id: c for c in session.exec(select(Creature)).all()}
    best = {}
    completed = set()
    echoes = set()
    animus = set()
    rows = session.exec(select(BestiaryProgress, Creature).join(Creature, Creature.id == BestiaryProgress.creature_id)
        .join(Character, Character.id == BestiaryProgress.character_id).where(*scope)).all()
    states = {(p.character_id, p.creature_id): (p.kills, p.echo_warden_completed, p.animus_mastery, c) for p, c in rows}
    if projection:
        allowed = set(session.exec(select(Character.id).where(*scope)).all())
        catalogs = {c.id:c for c in session.exec(select(Creature).where(Creature.id.in_(projection.get("bestiary", {})))).all()}
        cid = projection["character_id"]
        if cid in allowed:
            for key, kills in projection.get("bestiary", {}).items():
                if key in catalogs:
                    old = states.get((cid, key))
                    states[(cid, key)] = (kills, old[1] if old else False, old[2] if old else False, catalogs[key])
    for kills, echo, mastery, creature in states.values():
        cap = max(0, creature.kills_required)
        best[creature.id] = max(best.get(creature.id, 0), min(max(0, kills), cap))
        if cap and kills >= cap:
            completed.add(creature.id)
        if echo:
            echoes.add(creature.id)
        if mastery:
            animus.add(creature.id)
    bosses = set()
    boss_points = {}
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
        if boss.stage_3_kills > 0:
            boss_points[boss.id] = max(boss_points.get(boss.id, 0), boss_points_earned(max(0, kills), boss))
    hunts = set(session.exec(select(HuntImport.content_hash).join(Character, Character.id == HuntImport.character_id)
        .where(*scope)).all())
    if additional_hunt_hash:
        hunts.add(additional_hunt_hash)
    classes = {}
    for creature in catalogue.values():
        if creature.bestiary_class and creature.kills_required > 0:
            classes.setdefault(creature.bestiary_class.strip().casefold(), set()).add(creature.id)
    completed_classes = {catalogue[key].bestiary_class.strip().casefold() for key in completed
                         if catalogue[key].bestiary_class and catalogue[key].bestiary_class.strip()}
    completed_quests = set()
    accesses = set()
    quest_rows = session.exec(select(QuestProgress).join(Character, Character.id == QuestProgress.character_id).where(*scope)).all()
    for progress in quest_rows:
        definition = BY_SLUG.get(progress.quest_slug)
        if definition is None:
            continue
        status, unlocked = effective_progress(definition, progress)
        accesses.update((progress.quest_slug, milestone) for milestone in unlocked)
        if status == "completed":
            completed_quests.add(progress.quest_slug)
    metrics = {"animus": len(animus), "quests": len(completed_quests), "accesses": len(accesses), "valid_kills": sum(best.values()), "completed": len(completed), "echo": len(echoes), "bosses": len(bosses), "hunts": len(hunts),
               "explored": sum(value > 0 for value in best.values()), "classes": len(completed_classes),
               "charm": sum(max(0, catalogue[key].charm_points) for key in completed), "boss_points": sum(boss_points.values())}
    from app.services.streaks import streak_payload
    ids = session.exec(select(Character.id).where(*scope)).all()
    metrics["streak"] = max((streak_payload(session, cid, added_kills=(projection.get("hunt_valid_kills", 0) if projection and cid == projection["character_id"] else 0))["best"] for cid in ids), default=0)
    from app.services.market_achievements import market_progress
    metrics.update(market_progress(session,owner,character_id))
    items = []
    for family, title, label, thresholds in TRACKS:
        for index, target in enumerate(thresholds):
            current = metrics[family]
            items.append({"id": f"{family}_{target}", "family": family, "title": STREAK_TITLES[target] if family == "streak" else title,
                "tier": TIERS[index], "level": index + 1, "label": label, "target": target, "current": current,
                "unlocked": current >= target, "percent": round(min(current / target, 1) * 100, 2), "secret": False})
    from app.services.world_board import contribution_progress
    community=contribution_progress(session,owner,character_id)
    community_badges=(
        ('world_board_first','Olhos do Mundo','Compartilhe uma consulta reconhecida do World Board no dia de jogo atual.',1,min(community['reports'],1),1,'Bronze'),
        ('world_board_sentinel','Sentinela','Contribua com consultas válidas em sete dias de jogo diferentes.',7,community['days'],2,'Prata'),
        ('world_board_trusted','Explorador confiável','Tenha consultas de três dias diferentes confirmadas por pelo menos duas outras contas em cada consulta.',3,community['confirmed_days'],3,'Ouro'),
    )
    for key,title,label,target,current,level,tier in community_badges:
        items.append({'id':key,'family':'community','title':title,'tier':tier,'level':level,'label':label,'target':target,'current':current,
                      'unlocked':current>=target,'percent':round(min(1,current/target)*100,2),'secret':False})
    secrets = _secret_badges({catalogue[key].name.strip().casefold() for key in completed}, completed, echoes, metrics, classes, animus, completed_quests)
    visible_total = len(items)
    items.extend(secrets)
    return {"items": items, "metrics": metrics, "unlocked": sum(item["unlocked"] for item in items),
            "total": visible_total + SECRET_BADGE_TOTAL, "secret_unlocked": len(secrets), "secret_locked": SECRET_BADGE_TOTAL - len(secrets)}


def public_badges(session: Session, character: Character):
    from app.services.frames import appearance
    if not character.guild_public or not appearance(session, character.owner_id).badges_public:
        return {"shared": False}
    data = build_achievements(session, character.owner_id)
    fields = ("id", "family", "title", "tier", "level", "label", "target", "secret")
    items = [{key: item[key] for key in fields} for item in data["items"] if item["unlocked"]]
    return {"shared": True, "scope": "account", "items": items, "unlocked": len(items), "total": data["total"]}
