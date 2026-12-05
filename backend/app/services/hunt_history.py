"""Paginated history without per-hunt queries or external item enrichment."""
from bisect import bisect_right
from datetime import timezone
from sqlalchemy import func
from sqlmodel import Session, select
from app.models import BestiaryUpdate, Boss, Creature, HuntImport
from app.services.hunt_analyser import parse_hunt_analyser, parse_hunt_duration_seconds, parse_hunt_metadata
from app.services.hunt_service import normalize_name, _stored_loot_items, _collected_gold, _per_hour


def _stamp(value):
    return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc).replace(tzinfo=None)


def history_page(session: Session, character_id: int, page: int, page_size: int) -> dict:
    condition = HuntImport.character_id == character_id
    total = session.exec(select(func.count()).select_from(HuntImport).where(condition)).one()
    hunts = session.exec(select(HuntImport).where(condition)
        .order_by(HuntImport.created_at.desc(), HuntImport.id.desc())
        .offset((page-1)*page_size).limit(page_size)).all()
    if not hunts:
        return {'items': [], 'total': total, 'page': page, 'page_size': page_size}
    creatures = {normalize_name(row.name): row for row in session.exec(select(Creature)).all()}
    bosses = {normalize_name(name) for name in session.exec(select(Boss.name)).all()}
    parsed = {hunt.id: parse_hunt_analyser(hunt.raw_text) for hunt in hunts}
    relevant_ids = {creatures[normalize_name(row.name)].id for rows in parsed.values() for row in rows
                    if normalize_name(row.name) in creatures}
    timeline = {}
    if relevant_ids:
        updates = session.exec(select(BestiaryUpdate.creature_id, BestiaryUpdate.previous_kills,
            BestiaryUpdate.created_at, BestiaryUpdate.id).where(
                BestiaryUpdate.character_id == character_id,
                BestiaryUpdate.creature_id.in_(relevant_ids),
                BestiaryUpdate.source == 'hunt_analyser',
                BestiaryUpdate.created_at <= max(hunt.created_at for hunt in hunts))
            .order_by(BestiaryUpdate.created_at, BestiaryUpdate.id)).all()
        for creature_id, previous, stamp, _ in updates:
            times, values = timeline.setdefault(creature_id, ([], []))
            times.append(_stamp(stamp)); values.append(previous)
    items = []
    for hunt in hunts:
        rows = parsed[hunt.id]
        loot = _stored_loot_items(hunt)
        duration = hunt.duration_seconds if hunt.analyser_data_json else (parse_hunt_duration_seconds(hunt.raw_text) or hunt.duration_seconds)
        valid = 0
        matched = 0
        for row in rows:
            key = normalize_name(row.name)
            creature = creatures.get(key)
            matched += int(creature is not None or key in bosses)
            if creature:
                times, values = timeline.get(creature.id, ([], []))
                index = bisect_right(times, _stamp(hunt.created_at))-1
                if index >= 0:
                    valid += min(row.kills, max((creature.kills_required or 0)-values[index], 0))
        kills = sum(row.kills for row in rows)
        items.append({'id': hunt.id, 'character_id': character_id, 'created_at': hunt.created_at,
            'content_hash': hunt.content_hash, 'loot_items': [], 'summary': {
                **parse_hunt_metadata(hunt.raw_text), 'total_kills': kills, 'significant_kills': valid,
                'duration_seconds': duration, 'kills_per_hour': _per_hour(kills, duration),
                'matched_creatures': matched, 'unmatched_creatures': len(rows)-matched,
                'looted_item_types': len(loot), 'looted_item_quantity': sum(item['amount'] for item in loot),
                'collected_gold': _collected_gold(loot)}})
    return {'items': items, 'total': total, 'page': page, 'page_size': page_size}
