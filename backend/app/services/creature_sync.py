import json
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from sqlmodel import Session, select

from app.models import Creature

BESTIARY_CREATURES_URL = "https://tibiadata.bytewizards.de/api/v1/bestiary/creatures"
CREATURES_URL = "https://tibiadata.bytewizards.de/api/v1/creatures"
ASSET_URL = "https://tibiadata.bytewizards.de/api/v1/assets"
PAGE_SIZE = 100

STAGES_BY_KILLS = {
    5: [2, 3, 5],
    25: [5, 10, 25],
    250: [10, 100, 250],
    500: [25, 250, 500],
    1000: [50, 500, 1000],
    2500: [100, 1000, 2500],
    5000: [200, 2000, 5000],
}

CHARM_POINTS_BY_KILLS = {
    25: 1,
    250: 5,
    500: 15,
    1000: 25,
    2500: 50,
    5000: 100,
}

# TibiaData currently reports some entries as 2/3/5 with doubled charm points
# even when the in-game Bestiary uses the normal threshold for their class.
CREATURE_KILL_OVERRIDES = {
    "animated snowman": 1000,
    "askarak lord": 1000,
    "askarak prince": 1000,
    "baleful bunny": 1000,
    "bellicose orger": 1000,
    "cow": 1000,
    "crypt defiler": 500,
    "death priest": 1000,
    "deepling master librarian": 1000,
    "deepling tyrant": 2500,
    "diamond servant replica": 1000,
    "elder mummy": 1000,
    "feverish citizen": 500,
    "firestarter": 500,
    "ghost wolf": 500,
    "ghoulish hyaena": 1000,
    "golden servant replica": 1000,
    "grave guard": 1000,
    "grave robber": 500,
    "haunted dragon": 2500,
    "hive overseer": 2500,
    "honey elemental": 1000,
    "honour guard": 500,
    "horse (taupe)": 250,
    "ice dragon": 1000,
    "iks churrascan": 1000,
    "insectoid scout": 500,
    "kollos": 1000,
    "ladybug": 500,
    "lizard commander": 500,
    "loricate orger": 1000,
    "manta ray": 1000,
    "minotaur invader": 1000,
    "orger": 1000,
    "percht": 1000,
    "renegade quara constrictor": 1000,
    "renegade quara hydromancer": 1000,
    "renegade quara mantassin": 1000,
    "renegade quara pincher": 1000,
    "renegade quara predator": 1000,
    "roast pork": 1000,
    "sacred spider": 1000,
    "sandstone scorpion": 1000,
    "schiach": 1000,
    "sea captain": 500,
    "seacrest serpent": 2500,
    "shaburak lord": 1000,
    "shaburak prince": 1000,
    "squidgy slime": 500,
    "spidris": 1000,
    "spidris elite": 1000,
    "starving wolf": 500,
    "tomb servant": 1000,
    "white deer": 250,
    "wild horse": 250,
}

SUPPLEMENTAL_BESTIARY_CREATURES = [
    ("Animated Feather", "Hard", "1671"),
    ("Biting Book", "Hard", "1656"),
    ("Bluebeak", "Hard", "2673"),
    ("Brain Squid", "Hard", "1653"),
    ("Bramble Wyrmling", "Hard", "2671"),
    ("Burning Book", "Hard", "1663"),
    ("Cinder Wyrmling", "Hard", None),
    ("Crusader", "Hard", "2677"),
    ("Cursed Book", "Hard", "1655"),
    ("Energetic Book", "Hard", "1665"),
    ("Energuardian of Tales", "Hard", "1666"),
    ("Flying Book", "Medium", "1654"),
    ("Guardian of Tales", "Hard", "1659"),
    ("Hawk Hopper", "Medium", "2674"),
    ("Headwalker", "Hard", "2672"),
    ("Icecold Book", "Hard", "1664"),
    ("Ink Blob", "Hard", "1658"),
    ("Ink Splash", "Medium", None),
    ("Lion Hydra", "Hard", "2678"),
    ("Rage Squid", "Hard", "1668"),
    ("Shell Drake", "Hard", None),
    ("Squid Warden", "Hard", "1669"),
]

KILLS_BY_DIFFICULTY = {
    "Harmless": 25,
    "Trivial": 250,
    "Easy": 500,
    "Medium": 1000,
    "Hard": 2500,
    "Challenging": 5000,
}


class CreatureSyncError(RuntimeError):
    pass


@dataclass(frozen=True)
class NormalizedCreature:
    name: str
    bestiary_class: str | None
    difficulty: str | None
    kills_required: int
    charm_points: int
    external_id: str | None
    stage_1_kills: int = 0
    stage_2_kills: int = 0
    stage_3_kills: int = 0
    image_url: str | None = None


def normalize_creature(payload: dict[str, Any]) -> NormalizedCreature | None:
    name = payload.get("creatureName")
    if not isinstance(name, str) or not name.strip():
        return None

    key = _normalize_name(name)
    override_kills = CREATURE_KILL_OVERRIDES.get(key)
    stages = STAGES_BY_KILLS[override_kills] if override_kills is not None else _extract_stage_requirements(payload)
    kills_required = stages[-1] if stages else int(payload.get("totalKillsRequired") or 0)
    charm_points = (
        CHARM_POINTS_BY_KILLS[override_kills]
        if override_kills in CHARM_POINTS_BY_KILLS
        else int(payload.get("charmPoints") or 0)
    )

    return NormalizedCreature(
        name=name.strip(),
        bestiary_class=payload.get("className"),
        difficulty=payload.get("difficulty"),
        kills_required=kills_required,
        charm_points=charm_points,
        external_id=str(payload["creatureId"]) if payload.get("creatureId") is not None else None,
        stage_1_kills=stages[0] if len(stages) > 0 else 0,
        stage_2_kills=stages[1] if len(stages) > 1 else 0,
        stage_3_kills=stages[2] if len(stages) > 2 else kills_required,
    )


def _extract_stage_requirements(payload: dict[str, Any]) -> list[int]:
    level_requirements = payload.get("levelRequirements")
    if isinstance(level_requirements, list):
        return sorted(
            int(row["killsRequired"])
            for row in level_requirements
            if isinstance(row, dict) and row.get("killsRequired") is not None
        )

    return []


def _fetch_paginated(url: str, list_key: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    page = 1
    total_count = None

    while True:
        query = urlencode({"page": page, "pageSize": PAGE_SIZE, "sort": "name"})
        request = Request(f"{url}?{query}", headers={"Accept": "application/json"})
        try:
            with urlopen(request, timeout=20) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise CreatureSyncError(f"Could not fetch TibiaData creatures: {exc}") from exc

        page_items = data.get(list_key)
        if not isinstance(page_items, list):
            raise CreatureSyncError(f"Unexpected TibiaData response: missing {list_key} list")

        total_count = data.get("totalCount", total_count)
        for item in page_items:
            if isinstance(item, dict):
                items.append(item)

        if not page_items:
            break
        if isinstance(total_count, int) and len(items) >= total_count:
            break
        page += 1

    return items


def _extract_image_url(payload: dict[str, Any]) -> str | None:
    primary_image = payload.get("primaryImage")
    if not isinstance(primary_image, dict):
        return None

    asset_id = primary_image.get("assetId")
    if asset_id is None:
        return None
    return f"{ASSET_URL}/{asset_id}"


def fetch_creature_images() -> dict[str, str]:
    rows = _fetch_paginated(CREATURES_URL, "items")
    images: dict[str, str] = {}
    for row in rows:
        name = row.get("name")
        image_url = _extract_image_url(row)
        if isinstance(name, str) and image_url:
            images[_normalize_name(name)] = image_url
    return images


def fetch_bestiary_creatures() -> list[NormalizedCreature]:
    bestiary_rows = _fetch_paginated(BESTIARY_CREATURES_URL, "creatures")
    images_by_name = fetch_creature_images()
    creatures: list[NormalizedCreature] = []

    for item in bestiary_rows:
        normalized = normalize_creature(item)
        if normalized is not None:
            creatures.append(
                NormalizedCreature(
                    name=normalized.name,
                    bestiary_class=normalized.bestiary_class,
                    difficulty=normalized.difficulty,
                    kills_required=normalized.kills_required,
                    charm_points=normalized.charm_points,
                    external_id=normalized.external_id,
                    stage_1_kills=normalized.stage_1_kills,
                    stage_2_kills=normalized.stage_2_kills,
                    stage_3_kills=normalized.stage_3_kills,
                    image_url=images_by_name.get(_normalize_name(normalized.name)),
                )
            )

    existing_names = {_normalize_name(creature.name) for creature in creatures}
    for name, difficulty, external_id in SUPPLEMENTAL_BESTIARY_CREATURES:
        if _normalize_name(name) in existing_names:
            continue
        kills_required = KILLS_BY_DIFFICULTY[difficulty]
        stages = STAGES_BY_KILLS[kills_required]
        creatures.append(
            NormalizedCreature(
                name=name,
                bestiary_class="Inkborn",
                difficulty=difficulty,
                kills_required=kills_required,
                charm_points=CHARM_POINTS_BY_KILLS[kills_required],
                external_id=external_id,
                stage_1_kills=stages[0],
                stage_2_kills=stages[1],
                stage_3_kills=stages[2],
            )
        )

    return creatures


def _normalize_name(value: str) -> str:
    return " ".join(value.lower().strip().split())


def sync_creatures(session: Session) -> dict:
    incoming = fetch_bestiary_creatures()
    existing = session.exec(select(Creature)).all()
    by_name = {_normalize_name(creature.name): creature for creature in existing}

    created = 0
    updated = 0
    skipped = 0

    for item in incoming:
        key = _normalize_name(item.name)
        creature = by_name.get(key)
        if creature is None:
            session.add(
                Creature(
                    name=item.name,
                    bestiary_class=item.bestiary_class,
                    difficulty=item.difficulty,
                    kills_required=item.kills_required,
                    stage_1_kills=item.stage_1_kills,
                    stage_2_kills=item.stage_2_kills,
                    stage_3_kills=item.stage_3_kills,
                    charm_points=item.charm_points,
                    external_id=item.external_id,
                    image_url=item.image_url,
                )
            )
            created += 1
            continue

        changed = False
        for field, value in (
            ("bestiary_class", item.bestiary_class),
            ("difficulty", item.difficulty),
            ("kills_required", item.kills_required),
            ("stage_1_kills", item.stage_1_kills),
            ("stage_2_kills", item.stage_2_kills),
            ("stage_3_kills", item.stage_3_kills),
            ("charm_points", item.charm_points),
            ("external_id", item.external_id),
            ("image_url", item.image_url),
        ):
            if getattr(creature, field) != value:
                setattr(creature, field, value)
                changed = True

        if changed:
            session.add(creature)
            updated += 1
        else:
            skipped += 1

    session.commit()
    return {
        "status": "ok",
        "message": "Creature catalog synchronized",
        "received": len(incoming),
        "created": created,
        "updated": updated,
        "skipped": skipped,
    }
