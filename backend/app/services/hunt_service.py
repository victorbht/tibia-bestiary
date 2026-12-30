from app.services.loot_value_relevance import highlight_loot_values
import hashlib
import html
import json
import re
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from sqlmodel import Session, select

from app.models import BestiaryProgress, BestiaryUpdate, Boss, BosstiaryProgress, Creature, HuntImport
from app.services.bosstiary_service import set_boss_progress_absolute
from app.services.bestiary_service import add_progress_increment, progress_metrics
from app.database import begin_character_write
from app.services.progress_history import capture_state, record_change
from app.services.hunt_analyser import (
    ParsedKill,
    ParsedLootItem,
    normalize_hunt_payload,
    parse_hunt_analyser,
    parse_hunt_duration_seconds,
    parse_hunt_metadata,
    parse_hunt_session_range,
    parse_looted_items,
)
from app.services.item_relevance import item_relevance
from app.services.market_prices import character_market_prices
from app.services.item_market import canonical_item_name, item_npc_values, sync_item_npc_values
from app.services.paw_fur_service import active_paw_fur_matches, apply_paw_fur_hunt_updates

ITEM_DATA_API_URL = "https://tibiadata.bytewizards.de/api/v1/items"
ITEM_ASSET_API_URL = "https://tibiadata.bytewizards.de/api/v1/assets"
# Verified client sprite for an item absent from the primary provider's catalogue.
ITEM_SPRITE_FALLBACKS = {"piercing bolt": "https://media.tibia.gg/client/images/items/7363.png"}


def normalize_hunt_text(text: str) -> str:
    return normalize_hunt_payload(text)


def content_hash(text: str) -> str:
    return hashlib.sha256(normalize_hunt_text(text).encode("utf-8")).hexdigest()


def normalize_name(value: str) -> str:
    return " ".join(value.lower().strip().split())


@lru_cache(maxsize=2048)
def resolve_item_sprite_url(item_name: str) -> str | None:
    normalized = normalize_name(item_name)
    for article in ("a ", "an "):
        if normalized.startswith(article):
            normalized = normalized[len(article) :]
            break
    from app.services.rattica_reference import ITEMS
    reference=ITEMS.get(normalized)
    if reference and reference.get('image_url'):return reference['image_url']
    if normalized in ITEM_SPRITE_FALLBACKS:
        return ITEM_SPRITE_FALLBACKS[normalized]
    request = Request(
        f"{ITEM_DATA_API_URL}/{quote(normalized, safe='')}",
        headers={"User-Agent": "TibiaBestiaryTracker/1.0", "Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=15) as response:
            payload = json.load(response)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError):
        return None
    images = payload.get("images") if isinstance(payload, dict) else None
    if not isinstance(images, list) or not images:
        return None
    asset_id = images[0].get("assetId")
    return f"{ITEM_ASSET_API_URL}/{asset_id}" if isinstance(asset_id, int) else None


def _creature_map(session: Session) -> dict[str, Creature]:
    return {normalize_name(creature.name): creature for creature in session.exec(select(Creature)).all()}


def _boss_map(session: Session) -> dict[str, Boss]:
    return {normalize_name(boss.name): boss for boss in session.exec(select(Boss)).all()}


def _boss_kills(session: Session, character_id: int, boss_id: int) -> int:
    progress = session.exec(select(BosstiaryProgress).where(
        BosstiaryProgress.character_id == character_id,
        BosstiaryProgress.boss_id == boss_id,
    )).first()
    return progress.kills if progress else 0


def _progress_kills(session: Session, character_id: int, creature_id: int) -> int:
    progress = session.exec(
        select(BestiaryProgress).where(
            BestiaryProgress.character_id == character_id,
            BestiaryProgress.creature_id == creature_id,
        )
    ).first()
    return progress.kills if progress else 0


def is_duplicate_import(session: Session, character_id: int, hash_value: str) -> bool:
    return (
        session.exec(
            select(HuntImport).where(
                HuntImport.character_id == character_id,
                HuntImport.content_hash == hash_value,
            )
        ).first()
        is not None
    )


def build_hunt_preview(session: Session, character_id: int, text: str, *, check_overlap: bool = True) -> dict:
    differential = build_differential_hunt_text(session, character_id, text) if check_overlap else None
    effective_text = differential["text"] if differential else text
    hash_value = content_hash(effective_text)
    creatures = _creature_map(session)
    bosses = _boss_map(session)
    items = []
    loot_items = _enrich_hunt_loot(session, character_id, _loot_items_payload(parse_looted_items(effective_text)))
    duration_seconds = differential["metadata"]["duration_seconds"] if differential else parse_hunt_duration_seconds(effective_text)
    killed_by_name: dict[str, int] = {}

    for row in parse_hunt_analyser(effective_text):
        killed_by_name[normalize_name(row.name)] = killed_by_name.get(normalize_name(row.name), 0) + row.kills
        creature = creatures.get(normalize_name(row.name))
        boss = bosses.get(normalize_name(row.name)) if creature is None else None
        if boss is not None:
            previous = _boss_kills(session, character_id, boss.id)
            metrics = progress_metrics(previous + row.kills, boss.stage_3_kills)
            items.append({
                "name": boss.name, "boss_id": boss.id, "matched": True,
                "image_url": boss.image_url, "category": boss.category,
                "catalog": "bosstiary", "previous_kills": previous,
                "added_kills": row.kills, "significant_kills": 0,
                "new_kills": previous + row.kills, "kills_required": boss.stage_3_kills,
                **metrics, "kills_per_hour": _per_hour(row.kills, duration_seconds),
            })
            continue
        if creature is None:
            items.append(
                {
                    "name": row.name,
                    "kills": row.kills,
                    "matched": False,
                    "kills_per_hour": _per_hour(row.kills, duration_seconds),
                }
            )
            continue

        previous = _progress_kills(session, character_id, creature.id)
        new_value = previous + row.kills
        significant_kills = min(row.kills, max((creature.kills_required or 0) - previous, 0))
        metrics = progress_metrics(new_value, creature.kills_required or 0)
        items.append(
            {
                "name": creature.name,
                "image_url": creature.image_url, "bestiary_class": creature.bestiary_class,
                "creature_id": creature.id,
                "matched": True,
                "previous_kills": previous,
                "added_kills": row.kills,
                "significant_kills": significant_kills,
                "new_kills": new_value,
                "kills_required": creature.kills_required,
                "remaining_kills": metrics["remaining_kills"],
                "progress_percent": metrics["progress_percent"],
                "completed": metrics["completed"],
                "kills_per_hour": _per_hour(row.kills, duration_seconds),
            }
        )

    from app.services.hunt_spots import suggest_spots
    return {
        "spot_suggestions": suggest_spots(effective_text) if check_overlap else [],
        "duplicated": bool(differential and differential["metadata"]["fully_imported"]) or is_duplicate_import(session, character_id, hash_value),
        "content_hash": hash_value,
        "summary": _preview_summary(items, effective_text, loot_items, duration_seconds),
        "items": items,
        "loot_items": loot_items,
        "paw_fur_matches": active_paw_fur_matches(session, character_id, killed_by_name),
        "differential": differential["metadata"] if differential else None,
    }


def _collected_gold(loot_items: list[dict]) -> int:
    coin_values = {"gold coin": 1, "platinum coin": 100, "crystal coin": 10000}
    return sum(
        int(item["amount"]) * coin_values.get(canonical_item_name(item["name"]), 0)
        for item in loot_items
    )


def _preview_summary(items: list[dict], text: str, loot_items: list[dict], duration_seconds: int) -> dict:
    from app.services.hunt_spots import session_metrics
    matched = [item for item in items if item.get("matched")]
    unmatched = [item for item in items if not item.get("matched")]
    total_kills = sum(int(item.get("added_kills", item.get("kills", 0))) for item in items)
    significant_kills = sum(int(item.get("significant_kills", 0)) for item in matched)
    return {
        **session_metrics(text, duration_seconds),
        "duration_seconds": duration_seconds,
        "kills_per_hour": _per_hour(total_kills, duration_seconds),
        "total_kills": total_kills,
        "significant_kills": significant_kills,
        "matched_creatures": len(matched),
        "unmatched_creatures": len(unmatched),
        "looted_item_types": len(loot_items),
        "looted_item_quantity": sum(int(item["amount"]) for item in loot_items),
        "collected_gold": _collected_gold(loot_items),
    }


def import_hunt_analyser(
    session: Session,
    character_id: int,
    text: str,
    adjustments: list[dict] | None = None,
    paw_fur_updates: list[dict] | None = None,
    include_impact: bool = False,
    loot_adjustments: list[dict] | None = None,
    spot_slug: str | None = None,
) -> dict:
    from app.services.hunt_spots import validate_spot
    validate_spot(spot_slug)
    begin_character_write(session)
    before = capture_state(session, character_id)
    impact = None
    if include_impact:
        from app.services.hunt_impact import hunt_impact
        impact = hunt_impact(session, character_id, text, adjustments or [], reveal_secrets=True)
    differential = build_differential_hunt_text(session, character_id, text)
    effective_text = differential["text"] if differential else text
    if differential and differential["metadata"]["fully_imported"]:
        return {"duplicate": True}
    from app.services.hunt_overlap import source_snapshot
    analyser_data = source_snapshot(effective_text, differential["intervals"] if differential else None)
    adjusted_text = apply_hunt_kill_adjustments(session, effective_text, adjustments or [])
    if adjusted_text is None:
        return {"duplicate": False, "error": "invalid_adjustment"}
    corrected_loot = _adjust_loot_items(_loot_items_payload(parse_looted_items(adjusted_text)), loot_adjustments or [])
    if corrected_loot is None:
        return {"duplicate": False, "error": "invalid_loot_adjustment"}
    text = adjusted_text
    hash_value = content_hash(text)
    if is_duplicate_import(session, character_id, hash_value):
        return {"duplicate": True}

    creatures = _creature_map(session)
    bosses = _boss_map(session)
    imported = []
    unmatched = []
    significant_kills = 0

    parsed: list[ParsedKill] = parse_hunt_analyser(text)
    for row in parsed:
        creature = creatures.get(normalize_name(row.name))
        boss = bosses.get(normalize_name(row.name)) if creature is None else None
        if boss is not None:
            previous = _boss_kills(session, character_id, boss.id)
            set_boss_progress_absolute(session, character_id, boss, previous + row.kills)
            imported.append({
                "name": boss.name, "boss_id": boss.id, "catalog": "bosstiary",
                "previous_kills": previous, "added_kills": row.kills,
                "new_kills": previous + row.kills, "significant_kills": 0,
            })
            continue
        if creature is None:
            unmatched.append({"name": row.name, "kills": row.kills})
            continue

        previous, new_value = add_progress_increment(
            session=session,
            character_id=character_id,
            creature=creature,
            added_kills=row.kills,
            source="hunt_analyser",
        )
        effective_kills = min(row.kills, max((creature.kills_required or 0) - previous, 0))
        significant_kills += effective_kills
        imported.append(
            {
                "name": creature.name,
                "creature_id": creature.id,
                "previous_kills": previous,
                "added_kills": row.kills,
                "significant_kills": effective_kills,
                "new_kills": new_value,
            }
        )

    hunt_record = HuntImport(
            character_id=character_id,
            raw_text=text,
            content_hash=hash_value,
            loot_items_json=json.dumps({"items": corrected_loot, "edited": True}, ensure_ascii=False) if loot_adjustments else _dump_loot_items(parse_looted_items(text)),
            spot_slug=spot_slug,
            analyser_data_json=analyser_data,
            duration_seconds=differential["metadata"]["duration_seconds"] if differential else parse_hunt_duration_seconds(text),
        )
    session.add(hunt_record)
    paw_fur_imported = apply_paw_fur_hunt_updates(session, character_id, paw_fur_updates or [])
    if paw_fur_imported is None:
        return {"duplicate": False, "error": "invalid_paw_fur_update"}
    from app.services.hunt_ledger import make_ledger
    hunt_record.progress_json=json.dumps(make_ledger(session,character_id,imported,paw_fur_imported),ensure_ascii=False)
    session.flush()
    if significant_kills > 0:
        from app.services.streaks import start_streak_tracking
        start_streak_tracking(session, character_id)
    change = record_change(session, character_id, before, "hunt_import", "Importação de hunt", hunt_id=hunt_record.id)
    rewards = []
    if include_impact:
        from app.services.completion_rewards import completion_rewards
        rewards = completion_rewards(session, character_id, before, change)
    if impact is not None:
        from app.services.hunt_impact import confirm_challenge_impact
        impact = confirm_challenge_impact(session, character_id, impact)
    session.commit()
    return {
        "duplicate": False,
        "imported": imported,
        "unmatched": unmatched,
        "significant_kills": significant_kills,
        "paw_fur_imported": paw_fur_imported,
        "impact": impact,
        "completion_rewards": rewards,
    }


def build_differential_hunt_text(session: Session, character_id: int, text: str) -> dict | None:
    from fastapi import HTTPException
    from app.services.hunt_overlap import overlap_segments, grouped_counts, aggregate_counts
    overlap = overlap_segments(session, character_id, text)
    if overlap is None:
        return None
    found, intervals = overlap
    current_range = parse_hunt_session_range(text)
    current_kills, current_loot = grouped_counts(text), grouped_counts(text, True)
    previous_kills, previous_loot = aggregate_counts(found), aggregate_counts(found, True)
    # Decreasing cumulative counters indicate a reset or conflicting report, not new kills.
    for current, previous in ((current_kills, previous_kills), (current_loot, previous_loot)):
        if any(current.get(key, ("", 0))[1] < amount for key, (_, amount) in previous.items()):
            raise HTTPException(409, "As contagens deste analyser são menores que as hunts já registradas no período. Confira o intervalo e o histórico antes de importar.")
    diff_kills = _positive_difference(current_kills, previous_kills)
    diff_loot = _positive_difference(current_loot, previous_loot)
    fully_imported = not intervals
    if fully_imported and (diff_kills or diff_loot):
        raise HTTPException(409, "Todo este período já está registrado, mas as contagens são diferentes. Edite a hunt no histórico em vez de importar novamente.")
    start = intervals[0][0] if intervals else current_range[0]
    end = intervals[-1][1] if intervals else current_range[1]
    duration_seconds = sum(int((b-a).total_seconds()) for a,b in intervals)
    previous = max((row for row, _, _ in found), key=lambda row: row.id)
    effective_text = _build_text_hunt_payload(start=start, end=end, duration_seconds=duration_seconds,
                                             kills=diff_kills, loot=diff_loot)
    from app.services.hunt_spots import differential_metrics
    metrics_text = differential_metrics(text, found)
    effective_text = effective_text.replace("Killed Monsters:", metrics_text + "\nKilled Monsters:", 1)
    return {"text": effective_text, "intervals": intervals, "metadata": {
        "detected": True, "fully_imported": fully_imported,
        "previous_import_id": previous.id,
        "previous_import_ids": sorted(row.id for row, _, _ in found),
        "previous_import_count": len(found),
        "previous_session_data": parse_hunt_metadata(previous.raw_text).get("session_data"),
        "original_session_data": parse_hunt_metadata(text).get("session_data"),
        "applied_session_data": f"From {_format_session_datetime(start)} to {_format_session_datetime(end)}",
        "uncovered_periods": [f"From {_format_session_datetime(a)} to {_format_session_datetime(b)}" for a,b in intervals],
        "duration_seconds": duration_seconds,
    }}


def apply_hunt_kill_adjustments(session: Session, text: str, adjustments: list[dict]) -> str | None:
    adjusted_text = text
    for adjustment in adjustments:
        kills = int(adjustment.get("kills", 0))
        if kills < 0:
            return None

        target_name = adjustment.get("name")
        creature_id = adjustment.get("creature_id")
        creature = session.get(Creature, creature_id) if creature_id is not None else None
        if creature is not None:
            target_name = creature.name
        if not target_name:
            return None

        adjusted_text = _replace_hunt_kill(adjusted_text, str(target_name), kills)
        if adjusted_text is None:
            return None

    return adjusted_text


def list_hunt_imports(session: Session, character_id: int) -> list[dict]:
    imports = session.exec(
        select(HuntImport)
        .where(HuntImport.character_id == character_id)
        .order_by(HuntImport.created_at.desc())
    ).all()
    return [_build_import_summary(session, item) for item in imports]


def build_loot_item_tracker(session: Session, character_id: int) -> dict:
    imports = session.exec(
        select(HuntImport)
        .where(HuntImport.character_id == character_id)
        .order_by(HuntImport.created_at.asc())
    ).all()
    grouped: dict[str, dict[str, Any]] = {}
    total_duration_seconds = 0
    hunts_with_loot = 0

    for hunt_import in imports:
        loot_items = _stored_loot_items(hunt_import)
        duration_seconds = hunt_import.duration_seconds if hunt_import.analyser_data_json else (parse_hunt_duration_seconds(hunt_import.raw_text) or hunt_import.duration_seconds)
        total_duration_seconds += duration_seconds
        if loot_items:
            hunts_with_loot += 1

        session_range = parse_hunt_session_range(hunt_import.raw_text)
        occurred_at = session_range[1] if session_range else hunt_import.created_at
        for item in loot_items:
            key = canonical_item_name(item["name"])
            row = grouped.setdefault(
                key,
                {
                    "name": item["name"],
                    "total_amount": 0,
                    "hunt_count": 0,
                    "duration_seconds": 0,
                    "first_seen_at": occurred_at,
                    "last_seen_at": occurred_at,
                    "max_amount_in_hunt": 0,
                },
            )
            amount = int(item["amount"])
            row["total_amount"] += amount
            row["hunt_count"] += 1
            row["duration_seconds"] += duration_seconds
            row["first_seen_at"] = min(row["first_seen_at"], occurred_at)
            row["last_seen_at"] = max(row["last_seen_at"], occurred_at)
            row["max_amount_in_hunt"] = max(row["max_amount_in_hunt"], amount)

    market_values = item_npc_values(session, [str(row["name"]) for row in grouped.values()])
    user_prices = character_market_prices(session, character_id, [str(row["name"]) for row in grouped.values()])
    items = []
    for row in grouped.values():
        duration_seconds = int(row["duration_seconds"])
        relevance = item_relevance(str(row["name"]))
        market = market_values.get(canonical_item_name(str(row["name"])), {})
        unit_npc_value = market.get("unit_npc_value")
        user_price = user_prices.get(canonical_item_name(str(row["name"])), {})
        unit_market_value = user_price.get("unit_market_value")
        items.append(
            {
                **row,
                "amount_per_hour": _per_hour(int(row["total_amount"]), duration_seconds),
                "average_per_hunt": round(int(row["total_amount"]) / int(row["hunt_count"]), 2),
                "relevance": relevance,
                "is_relevant": bool(relevance),
                **market,
                "unit_npc_value": unit_npc_value,
                **user_price,
                "unit_market_value": unit_market_value,
                "total_market_value": int(row["total_amount"]) * unit_market_value if unit_market_value is not None else None,
                "total_npc_value": int(row["total_amount"]) * unit_npc_value if unit_npc_value else None,
            }
        )
    items=highlight_loot_values(items,"total_amount")
    items.sort(key=lambda item: (-item["total_amount"], item["name"].casefold()))

    return {
        "summary": {
            "total_hunts": len(imports),
            "hunts_with_loot": hunts_with_loot,
            "tracked_item_types": len(items),
            "relevant_item_types": sum(1 for item in items if item["is_relevant"]),
            "total_item_quantity": sum(item["total_amount"] for item in items),
            "total_duration_seconds": total_duration_seconds,
            "estimated_npc_value": sum(item["total_npc_value"] or 0 for item in items),
            "estimated_market_value": sum(item["total_market_value"] or 0 for item in items),
            "market_priced_item_types": sum(item["unit_market_value"] is not None for item in items),
            "priced_item_types": sum(1 for item in items if item["unit_npc_value"]),
            "npc_sale_only_item_types": sum(1 for item in items if item.get("npc_sale_only")),
            "npc_sale_only_value": sum(
                item["total_npc_value"] or 0 for item in items if item.get("npc_sale_only")
            ),
        },
        "items": items,
    }


def sync_loot_item_npc_values(session: Session, character_id: int) -> dict:
    imports = session.exec(select(HuntImport).where(HuntImport.character_id == character_id)).all()
    names: list[str] = []
    for hunt_import in imports:
        loot_items = _stored_loot_items(hunt_import)
        names.extend(str(item["name"]) for item in loot_items)
    return sync_item_npc_values(session, names)


def get_hunt_import_detail(session: Session, character_id: int, import_id: int) -> dict | None:
    hunt_import = session.get(HuntImport, import_id)
    if hunt_import is None or hunt_import.character_id != character_id:
        return None
    return _build_import_summary(session, hunt_import, include_items=True)


def rollback_hunt_import(session: Session, character_id: int, import_id: int) -> dict | None:
    begin_character_write(session)
    hunt_import = session.get(HuntImport, import_id)
    if hunt_import is None or hunt_import.character_id != character_id:
        return None
    before = capture_state(session, character_id, import_id)
    from app.services.hunt_ledger import unapply_recorded_tasks
    unapply_recorded_tasks(session,hunt_import)

    creatures = _creature_map(session)
    bosses = _boss_map(session)
    rolled_back = []
    unmatched = []

    for row in parse_hunt_analyser(hunt_import.raw_text):
        creature = creatures.get(normalize_name(row.name))
        boss = bosses.get(normalize_name(row.name)) if creature is None else None
        if boss is not None:
            previous = _boss_kills(session, character_id, boss.id)
            new_value = max(previous - row.kills, 0)
            set_boss_progress_absolute(session, character_id, boss, new_value)
            rolled_back.append({
                "name": boss.name, "boss_id": boss.id, "previous_kills": previous,
                "removed_kills": row.kills, "new_kills": new_value,
            })
            continue
        if creature is None:
            unmatched.append({"name": row.name, "kills": row.kills})
            continue

        progress = session.exec(
            select(BestiaryProgress).where(
                BestiaryProgress.character_id == character_id,
                BestiaryProgress.creature_id == creature.id,
            )
        ).first()
        previous = progress.kills if progress else 0
        new_value = max(previous - row.kills, 0)
        if progress is not None:
            progress.kills = new_value
            progress.updated_at = datetime.now(timezone.utc)

        session.add(
            BestiaryUpdate(
                character_id=character_id,
                creature_id=creature.id,
                previous_kills=previous,
                new_kills=new_value,
                difference=new_value - previous,
                source="hunt_analyser_rollback",
            )
        )
        rolled_back.append(
            {
                "name": creature.name,
                "creature_id": creature.id,
                "previous_kills": previous,
                "removed_kills": row.kills,
                "new_kills": new_value,
            }
        )

    session.delete(hunt_import)
    record_change(session, character_id, before, "hunt_rollback", f"Remoção da hunt #{import_id}", hunt_id=import_id)
    session.commit()
    return {"rolled_back": rolled_back, "unmatched": unmatched}


def update_hunt_import_kill(
    session: Session,
    character_id: int,
    import_id: int,
    *,
    kills: int,
    creature_id: int | None = None,
    name: str | None = None,
) -> dict | None:
    begin_character_write(session)
    hunt_import = session.get(HuntImport, import_id)
    if hunt_import is None or hunt_import.character_id != character_id:
        return None

    target_name = name
    target_creature = session.get(Creature, creature_id) if creature_id is not None else None
    if target_creature is not None:
        target_name = target_creature.name
    elif target_name:
        target_creature = _creature_map(session).get(normalize_name(target_name))
    if not target_name:
        return {"error": "missing_target"}

    parsed = parse_hunt_analyser(hunt_import.raw_text)
    current_row = next((row for row in parsed if normalize_name(row.name) == normalize_name(target_name or "")), None)
    if current_row is None:
        return {"error": "item_not_found"}

    old_kills = current_row.kills
    new_text = _replace_hunt_kill(hunt_import.raw_text, current_row.name, kills)
    if new_text is None:
        return {"error": "item_not_found"}

    new_hash = content_hash(new_text)
    duplicate = session.exec(
        select(HuntImport).where(
            HuntImport.character_id == character_id,
            HuntImport.content_hash == new_hash,
            HuntImport.id != import_id,
        )
    ).first()
    if duplicate is not None:
        return {"error": "duplicate"}

    before = capture_state(session, character_id, import_id)
    adjusted = None
    target_boss = _boss_map(session).get(normalize_name(target_name)) if target_creature is None else None
    if target_boss is not None:
        previous = _boss_kills(session, character_id, target_boss.id)
        new_value = max(previous + kills - old_kills, 0)
        set_boss_progress_absolute(session, character_id, target_boss, new_value)
        adjusted = {
            "name": target_boss.name, "boss_id": target_boss.id,
            "previous_kills": previous, "old_hunt_kills": old_kills,
            "new_hunt_kills": kills, "new_kills": new_value,
        }
    if target_creature is not None:
        progress = session.exec(
            select(BestiaryProgress).where(
                BestiaryProgress.character_id == character_id,
                BestiaryProgress.creature_id == target_creature.id,
            )
        ).first()
        previous = progress.kills if progress else 0
        new_value = max(previous + (kills - old_kills), 0)
        if progress is None:
            progress = BestiaryProgress(
                character_id=character_id,
                creature_id=target_creature.id,
                kills=new_value,
            )
            session.add(progress)
        else:
            progress.kills = new_value
            progress.updated_at = datetime.now(timezone.utc)

        session.add(
            BestiaryUpdate(
                character_id=character_id,
                creature_id=target_creature.id,
                previous_kills=previous,
                new_kills=new_value,
                difference=new_value - previous,
                source="hunt_analyser_edit",
            )
        )
        adjusted = {
            "name": target_creature.name,
            "creature_id": target_creature.id,
            "previous_kills": previous,
            "old_hunt_kills": old_kills,
            "new_hunt_kills": kills,
            "new_kills": new_value,
        }

    hunt_import.raw_text = new_text
    hunt_import.content_hash = new_hash
    from app.services.hunt_ledger import read_ledger
    ledger=read_ledger(hunt_import)
    if ledger is not None:
        if target_creature is not None and str(target_creature.id)in ledger['bestiary']:ledger['bestiary'][str(target_creature.id)]['kills']=kills
        if target_boss is not None and str(target_boss.id)in ledger['bosstiary']:ledger['bosstiary'][str(target_boss.id)]['kills']=kills
        hunt_import.progress_json=json.dumps(ledger,ensure_ascii=False)
    if not hunt_import.loot_items_json.lstrip().startswith("{"):
        hunt_import.loot_items_json = _dump_loot_items(parse_looted_items(new_text))
    if not hunt_import.analyser_data_json:
        hunt_import.duration_seconds = parse_hunt_duration_seconds(new_text)
    session.add(hunt_import)
    record_change(session, character_id, before, "hunt_edit", f"Edição de {current_row.name} na hunt #{import_id}", hunt_id=import_id)
    session.commit()
    session.refresh(hunt_import)

    return {
        "updated": {
            "name": current_row.name,
            "old_hunt_kills": old_kills,
            "new_hunt_kills": kills,
        },
        "progress": adjusted,
        "import": _build_import_summary(session, hunt_import, include_items=True),
    }


def _build_import_summary(session: Session, hunt_import: HuntImport, include_items: bool = False) -> dict:
    preview = build_hunt_preview(session, hunt_import.character_id, hunt_import.raw_text, check_overlap=False)
    loot_items = _enrich_hunt_loot(session, hunt_import.character_id, _stored_loot_items(hunt_import))
    parsed_duration_seconds = parse_hunt_duration_seconds(hunt_import.raw_text)
    duration_seconds = hunt_import.duration_seconds if hunt_import.analyser_data_json else (parsed_duration_seconds or hunt_import.duration_seconds or preview["summary"]["duration_seconds"])
    creatures = _creature_map(session)
    significant_kills = 0
    significant_creatures = []
    for row in parse_hunt_analyser(hunt_import.raw_text):
        creature = creatures.get(normalize_name(row.name))
        if creature is None:
            continue
        update = session.exec(
            select(BestiaryUpdate).where(
                BestiaryUpdate.character_id == hunt_import.character_id,
                BestiaryUpdate.creature_id == creature.id,
                BestiaryUpdate.created_at <= hunt_import.created_at,
                BestiaryUpdate.source == "hunt_analyser",
            ).order_by(BestiaryUpdate.created_at.desc(), BestiaryUpdate.id.desc())
        ).first()
        from app.services.hunt_ledger import baseline
        previous=baseline(hunt_import,creature.id,update.previous_kills if update else None)
        if previous is not None:
            valid = min(row.kills, max((creature.kills_required or 0) - previous, 0))
            significant_kills += valid
            if valid:
                significant_creatures.append({"creature_id": creature.id, "name": creature.name, "kills": valid})
    from app.services.hunt_spots import spot_info, session_metrics
    payload = {
        "spot_slug": hunt_import.spot_slug,
        "spot": spot_info(hunt_import.spot_slug),
        "id": hunt_import.id,
        "character_id": hunt_import.character_id,
        "content_hash": hunt_import.content_hash,
        "created_at": hunt_import.created_at,
        "summary": {
            **preview["summary"],
            **session_metrics(hunt_import.raw_text, duration_seconds),
            "significant_kills": significant_kills,
            "significant_creatures": significant_creatures,
            "duration_seconds": duration_seconds,
            "kills_per_hour": _per_hour(preview["summary"]["total_kills"], duration_seconds),
            "looted_item_types": len(loot_items),
            "looted_item_quantity": sum(int(item["amount"]) for item in loot_items),
            "collected_gold": _collected_gold(loot_items),
        },
        "loot_items": loot_items,
    }
    if include_items:
        payload["items"] = [{**item, "kills_per_hour": _per_hour(int(item.get("added_kills", item.get("kills", 0))), duration_seconds)} for item in preview["items"]]
        payload["raw_text"] = hunt_import.raw_text
    return payload


def _per_hour(value: int, duration_seconds: int) -> int | None:
    if duration_seconds <= 0:
        return None
    return round((value * 3600) / duration_seconds)


def _rows_by_name(rows: list[Any], amount_attr: str) -> dict[str, tuple[str, int]]:
    grouped: dict[str, tuple[str, int]] = {}
    for row in rows:
        name = getattr(row, "name")
        amount = int(getattr(row, amount_attr))
        key = normalize_name(name)
        previous_name, previous_amount = grouped.get(key, (name, 0))
        grouped[key] = (previous_name, previous_amount + amount)
    return grouped


def _positive_difference(
    current: dict[str, tuple[str, int]],
    previous: dict[str, tuple[str, int]],
) -> list[tuple[str, int]]:
    result = []
    for key, (name, amount) in current.items():
        previous_amount = previous.get(key, ("", 0))[1]
        diff = amount - previous_amount
        if diff > 0:
            result.append((name, diff))
    return result


def _build_text_hunt_payload(
    *,
    start: datetime,
    end: datetime,
    duration_seconds: int,
    kills: list[tuple[str, int]],
    loot: list[tuple[str, int]],
) -> str:
    lines = [
        f"Session data: From {_format_session_datetime(start)} to {_format_session_datetime(end)}",
        f"Session: {_format_duration(duration_seconds)}",
        "Killed Monsters:",
    ]
    lines.extend(f"  {amount}x {name}" for name, amount in kills)
    lines.append("Looted Items:")
    lines.extend(f"  {amount}x {name}" for name, amount in loot)
    return "\n".join(lines)


def _format_session_datetime(value: datetime) -> str:
    return value.strftime("%Y-%m-%d, %H:%M:%S")


def _format_duration(seconds: int) -> str:
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    return f"{hours:02d}:{minutes:02d}h"


def _loot_items_payload(rows: list[ParsedLootItem]) -> list[dict]:
    return _adjust_loot_items([{"name": row.name, "amount": row.amount} for row in rows], []) or []


def _loot_items_with_relevance(items: list[dict]) -> list[dict]:
    return [
        {
            **item,
            "relevance": relevance,
            "is_relevant": bool(relevance),
        }
        for item in items
        for relevance in [item_relevance(str(item["name"]))]
    ]


def _dump_loot_items(rows: list[ParsedLootItem]) -> str:
    return json.dumps(_loot_items_payload(rows), ensure_ascii=False, separators=(",", ":"))


def _load_loot_items(value: str | None) -> list[dict]:
    if not value:
        return []
    try:
        rows = json.loads(value)
    except json.JSONDecodeError:
        return []
    if isinstance(rows, dict):
        rows = rows.get("items", [])
    if not isinstance(rows, list):
        return []

    parsed = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = row.get("name")
        amount = row.get("amount")
        if isinstance(name, str) and isinstance(amount, int):
            parsed.append({"name": name, "amount": amount})
    return parsed


def _replace_hunt_kill(text: str, target_name: str, kills: int) -> str | None:
    json_payload = _load_json(text)
    if isinstance(json_payload, dict):
        updated_json = _replace_json_hunt_kill(json_payload, target_name, kills)
        if updated_json is None:
            return None
        return json.dumps(updated_json, ensure_ascii=False, indent=2)

    return _replace_text_hunt_kill(text, target_name, kills)


def _load_json(text: str) -> Any | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _replace_json_hunt_kill(payload: dict, target_name: str, kills: int) -> dict | None:
    killed_key = _case_insensitive_key(payload, "Killed Monsters")
    if killed_key is None:
        return None

    rows = payload.get(killed_key)
    if isinstance(rows, dict):
        for raw_name in list(rows.keys()):
            if normalize_name(str(raw_name)) == normalize_name(target_name):
                rows[raw_name] = kills
                return payload
        return None

    if not isinstance(rows, list):
        return None

    for index, row in enumerate(rows):
        if isinstance(row, str):
            match = re.match(r"^\s*([\d.,]+)x\s+(.+?)\s*$", row, re.IGNORECASE)
            if match and normalize_name(match.group(2)) == normalize_name(target_name):
                rows[index] = f"{kills}x {match.group(2).strip()}"
                return payload
            continue

        if not isinstance(row, dict):
            continue

        name_key = _first_existing_key(row, ["name", "creature", "monster"])
        if name_key is None or normalize_name(str(row.get(name_key))) != normalize_name(target_name):
            continue

        kills_key = _first_existing_key(row, ["kills", "count", "amount"]) or "Kills"
        row[kills_key] = kills
        return payload

    return None


def _replace_text_hunt_kill(text: str, target_name: str, kills: int) -> str | None:
    normalized_text = html.unescape(text)
    lines = normalized_text.splitlines()
    start = None

    for index, line in enumerate(lines):
        if line.strip().lower() == "killed monsters:":
            start = index + 1
            break

    if start is None:
        return None

    pattern = re.compile(r"^(\s*)([\d.,]+)x\s+(.+?)(\s*)$", re.IGNORECASE)
    for index in range(start, len(lines)):
        stripped = lines[index].strip()
        if not stripped:
            continue
        if stripped.endswith(":"):
            break

        match = pattern.match(lines[index])
        if not match:
            continue
        prefix, _raw_count, raw_name, suffix = match.groups()
        if normalize_name(raw_name) == normalize_name(target_name):
            lines[index] = f"{prefix}{kills}x {raw_name.strip()}{suffix}"
            return "\n".join(lines)

    return None


def _case_insensitive_key(payload: dict, key: str) -> str | None:
    target = key.lower()
    for raw_key in payload.keys():
        if str(raw_key).lower() == target:
            return raw_key
    return None


def _first_existing_key(payload: dict, candidates: list[str]) -> str | None:
    lowered = {str(key).lower(): key for key in payload.keys()}
    for candidate in candidates:
        key = lowered.get(candidate)
        if key is not None:
            return key
    return None



def _stored_loot_items(hunt_import: HuntImport) -> list[dict]:
    rows = _load_loot_items(hunt_import.loot_items_json)
    if not rows and not (hunt_import.loot_items_json or "").lstrip().startswith("{"):
        rows = _loot_items_payload(parse_looted_items(hunt_import.raw_text))
    return _adjust_loot_items(rows, []) or []


def _adjust_loot_items(items: list[dict], updates: list[dict]) -> list[dict] | None:
    grouped = {}
    for item in items:
        key = canonical_item_name(item["name"])
        if key not in grouped:
            grouped[key] = {"name": item["name"], "amount": 0}
        grouped[key]["amount"] += item["amount"]
    seen = set()
    for update in updates:
        key = canonical_item_name(update["name"])
        amount = update["amount"]
        if key not in grouped or key in seen or type(amount) is not int or not 0 <= amount <= 1_000_000_000:
            return None
        seen.add(key)
        grouped[key]["amount"] = amount
    return [item for item in grouped.values() if item["amount"] > 0]


def _enrich_hunt_loot(session: Session, character_id: int, items: list[dict]) -> list[dict]:
    values = item_npc_values(session, [row["name"] for row in items])
    user_prices = character_market_prices(session, character_id, [row["name"] for row in items])
    return highlight_loot_values([{**row, **values.get(canonical_item_name(row["name"]), {}), **user_prices.get(canonical_item_name(row["name"]), {})}
            for row in _loot_items_with_relevance(items)])


def update_hunt_loot(session: Session, character_id: int, import_id: int, updates: list[dict]) -> dict | None:
    begin_character_write(session)
    hunt = session.get(HuntImport, import_id)
    if hunt is None or hunt.character_id != character_id:
        return None
    before = capture_state(session, character_id, hunt_id=import_id)
    corrected = _adjust_loot_items(_stored_loot_items(hunt), updates)
    if corrected is None:
        return {"error": "invalid_loot_adjustment"}
    hunt.loot_items_json = json.dumps({"items": corrected, "edited": True}, ensure_ascii=False)
    session.add(hunt)
    record_change(session, character_id, before, "hunt_edit", "Correção de itens da hunt", hunt_id=hunt.id)
    session.commit()
    return get_hunt_import_detail(session, character_id, import_id)
