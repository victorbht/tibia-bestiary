from datetime import datetime, timezone
import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from sqlmodel import Session, select

from app.models import Boss, BosstiaryProgress
from app.services.boss_appearance import appearance_metadata
from app.services.boss_levels import boss_level_metadata

BOSS_CATEGORIES = {
    "Bane": {
        "stages": (25, 100, 300),
        "points": (5, 15, 30),
    },
    "Archfoe": {
        "stages": (5, 20, 60),
        "points": (10, 30, 60),
    },
    "Nemesis": {
        "stages": (1, 3, 5),
        "points": (10, 30, 60),
    },
}

TIBIA_WIKI_API_URL = "https://tibia.fandom.com/api.php"
TIBIA_WIKI_CATEGORIES = {
    "Bane": "Bane_Bosses",
    "Archfoe": "Archfoe_Bosses",
    "Nemesis": "Nemesis_Bosses",
}


class BossSyncError(RuntimeError):
    pass


def category_config(category: str) -> dict[str, tuple[int, int, int]]:
    return BOSS_CATEGORIES.get(category, BOSS_CATEGORIES["Archfoe"])


def boss_stage(kills: int, boss: Boss) -> int:
    if kills >= boss.stage_3_kills:
        return 3
    if kills >= boss.stage_2_kills:
        return 2
    if kills >= boss.stage_1_kills:
        return 1
    return 0


def boss_points_earned(kills: int, boss: Boss) -> int:
    stage = boss_stage(kills, boss)
    points = [boss.stage_1_points, boss.stage_2_points, boss.stage_3_points]
    return sum(points[:stage])


def build_bosstiary_rows(session: Session, character_id: int) -> list[dict[str, Any]]:
    bosses = session.exec(select(Boss).order_by(Boss.name)).all()
    progress_rows = session.exec(select(BosstiaryProgress).where(BosstiaryProgress.character_id == character_id)).all()
    progress_by_boss = {row.boss_id: row for row in progress_rows}

    rows: list[dict[str, Any]] = []
    for boss in bosses:
        progress = progress_by_boss.get(boss.id or 0)
        kills = progress.kills if progress else 0
        kills_required = boss.stage_3_kills
        capped_kills = min(kills, kills_required)
        rows.append(
            {
                "boss_id": boss.id,
                **appearance_metadata(boss.name),
                **boss_level_metadata(boss.name),
                "name": boss.name,
                "category": boss.category,
                "image_url": boss.image_url,
                "kills": kills,
                "kills_required": kills_required,
                "stage_1_kills": boss.stage_1_kills,
                "stage_2_kills": boss.stage_2_kills,
                "stage_3_kills": boss.stage_3_kills,
                "stage_1_points": boss.stage_1_points,
                "stage_2_points": boss.stage_2_points,
                "stage_3_points": boss.stage_3_points,
                "current_stage": boss_stage(kills, boss),
                "remaining_kills": max(kills_required - kills, 0),
                "progress_percent": round((capped_kills / kills_required) * 100, 2) if kills_required else 0,
                "boss_points_earned": boss_points_earned(kills, boss),
                "boss_points_total": boss.stage_1_points + boss.stage_2_points + boss.stage_3_points,
                "completed": kills >= kills_required,
            }
        )
    return rows


def build_bosstiary_dashboard(session: Session, character_id: int) -> dict[str, Any]:
    rows = build_bosstiary_rows(session, character_id)
    priority = [
        row
        for row in rows
        if row["kills"] > 0 and not row["completed"]
    ]
    priority.sort(key=lambda row: (row["remaining_kills"], -row["boss_points_total"], row["name"]))

    return {
        "summary": {
            "total": len(rows),
            "completed": sum(1 for row in rows if row["completed"]),
            "in_progress": sum(1 for row in rows if row["kills"] > 0 and not row["completed"]),
            "boss_points_earned": sum(row["boss_points_earned"] for row in rows),
            "boss_points_total": sum(row["boss_points_total"] for row in rows),
            "kills_earned": sum(min(row["kills"], row["kills_required"]) for row in rows),
            "kills_total": sum(row["kills_required"] for row in rows),
        },
        "priority": priority[:10],
    }


def set_boss_progress_absolute(session: Session, character_id: int, boss: Boss, kills: int) -> tuple[int, int]:
    progress = session.exec(
        select(BosstiaryProgress).where(
            BosstiaryProgress.character_id == character_id,
            BosstiaryProgress.boss_id == boss.id,
        )
    ).first()
    previous = progress.kills if progress else 0
    if progress is None:
        progress = BosstiaryProgress(character_id=character_id, boss_id=boss.id or 0, kills=kills)
        session.add(progress)
    else:
        progress.kills = kills
        progress.updated_at = datetime.now(timezone.utc)
        session.add(progress)
    return previous, kills


def _wiki_query(params: dict[str, Any]) -> dict[str, Any]:
    url = f"{TIBIA_WIKI_API_URL}?{urlencode(params)}"
    request = Request(url, headers={"User-Agent": "TibiaBestiaryTracker/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def _fetch_category(category: str) -> list[dict[str, Any]]:
    payload = _wiki_query(
        {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": f"Category:{TIBIA_WIKI_CATEGORIES[category]}",
            "cmnamespace": 0,
            "cmlimit": 500,
            "format": "json",
            "formatversion": 2,
        }
    )
    rows = payload.get("query", {}).get("categorymembers")
    if not isinstance(rows, list):
        raise BossSyncError(f"Unexpected TibiaWiki response for {category} bosses")
    return [{"name": row["title"], "category": category} for row in rows if row.get("title")]


def _fetch_sprite_urls(names: list[str]) -> dict[str, str]:
    sprites: dict[str, str] = {}
    for offset in range(0, len(names), 50):
        batch = names[offset : offset + 50]
        file_titles = [f"File:{name}.gif" for name in batch]
        payload = _wiki_query(
            {
                "action": "query",
                "titles": "|".join(file_titles),
                "prop": "imageinfo",
                "iiprop": "url",
                "format": "json",
                "formatversion": 2,
            }
        )
        pages = payload.get("query", {}).get("pages", [])
        for page in pages:
            image_info = page.get("imageinfo") or []
            title = str(page.get("title") or "")
            if image_info and title.startswith("File:") and title.endswith(".gif"):
                sprites[title[5:-4].casefold()] = image_info[0]["url"]
    return sprites


def fetch_bosstiary_catalog() -> list[dict[str, Any]]:
    try:
        rows = [
            row
            for category in TIBIA_WIKI_CATEGORIES
            for row in _fetch_category(category)
        ]
        sprites = _fetch_sprite_urls([row["name"] for row in rows])
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise BossSyncError(f"Could not fetch TibiaWiki Bosstiary catalog: {exc}") from exc

    for row in rows:
        row["image_url"] = sprites.get(row["name"].casefold())
    return rows


def sync_bosstiary_catalog(session: Session) -> dict[str, Any]:
    rows = fetch_bosstiary_catalog()

    existing = {boss.name.casefold(): boss for boss in session.exec(select(Boss)).all()}
    created = 0
    updated = 0
    unchanged = 0
    totals = {category: 0 for category in TIBIA_WIKI_CATEGORIES}

    for item in rows:
        name = str(item.get("name") or "").strip()
        if not name:
            continue
        category = str(item["category"])
        totals[category] += 1
        image_url = item.get("image_url")
        config = category_config(category)
        stages = config["stages"]
        points = config["points"]
        boss = existing.get(name.casefold())
        if boss is None:
            session.add(
                Boss(
                    name=name,
                    category=category,
                    stage_1_kills=stages[0],
                    stage_2_kills=stages[1],
                    stage_3_kills=stages[2],
                    stage_1_points=points[0],
                    stage_2_points=points[1],
                    stage_3_points=points[2],
                    image_url=image_url,
                    external_id=f"tibiawiki:{quote(name.casefold())}",
                )
            )
            created += 1
            continue

        changed = False
        expected = {
            "category": category,
            "stage_1_kills": stages[0],
            "stage_2_kills": stages[1],
            "stage_3_kills": stages[2],
            "stage_1_points": points[0],
            "stage_2_points": points[1],
            "stage_3_points": points[2],
            "external_id": f"tibiawiki:{quote(name.casefold())}",
        }
        for field, value in expected.items():
            if getattr(boss, field) != value:
                setattr(boss, field, value)
                changed = True
        if image_url and boss.image_url != image_url:
            boss.image_url = image_url
            changed = True
        if changed:
            session.add(boss)
            updated += 1
        else:
            unchanged += 1

    session.commit()
    return {
        "message": "Complete Bosstiary catalog synchronized",
        "source": "TibiaWiki/Fandom",
        "received": len(rows),
        "categories": totals,
        "created": created,
        "updated": updated,
        "unchanged": unchanged,
    }


# Kept as a compatibility alias for callers using the former function name.
sync_boostable_bosses = sync_bosstiary_catalog
