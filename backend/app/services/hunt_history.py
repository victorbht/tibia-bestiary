"""Paginated history without per-hunt queries or external item enrichment."""
from bisect import bisect_right
from datetime import timezone
from sqlalchemy import func
from sqlmodel import Session, select
from app.models import BestiaryUpdate, Boss, Creature, HuntImport
from app.services.hunt_analyser import parse_hunt_analyser, parse_hunt_duration_seconds, parse_hunt_metadata
from app.services.hunt_service import normalize_name, _stored_loot_items, _collected_gold, _per_hour
from app.services.hunt_ledger import baseline


def _stamp(value):
    return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc).replace(tzinfo=None)


def history_page(session: Session, character_id: int, page: int, page_size: int, spot_slug: str | None = None, *, since=None, until=None) -> dict:
    condition = HuntImport.character_id == character_id
    from app.services.hunt_spots import spot_info, session_metrics, compare_spot
    if spot_slug:
        condition = condition & (HuntImport.spot_slug.is_(None) if spot_slug == 'none' else HuntImport.spot_slug == spot_slug)
    if since is not None:condition = condition & (HuntImport.created_at >= since)
    if until is not None:condition = condition & (HuntImport.created_at < until)
    comparison = compare_spot(session, character_id, spot_slug, since=since, until=until) if spot_slug and spot_slug != 'none' else None
    total = session.exec(select(func.count()).select_from(HuntImport).where(condition)).one()
    hunts = session.exec(select(HuntImport).where(condition)
        .order_by(HuntImport.created_at.desc(), HuntImport.id.desc())
        .offset((page-1)*page_size).limit(page_size)).all()
    if not hunts:
        return {'items': [], 'total': total, 'page': page, 'page_size': page_size, 'comparison': comparison}
    creatures = {normalize_name(row.name): row for row in session.exec(select(Creature)).all()}
    bosses = {normalize_name(row.name): row for row in session.exec(select(Boss)).all()}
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
        valid_known = True
        matched = 0
        for row in rows:
            key = normalize_name(row.name)
            creature = creatures.get(key)
            matched += int(creature is not None or key in bosses)
            if creature:
                times, values = timeline.get(creature.id, ([], []))
                index = bisect_right(times, _stamp(hunt.created_at))-1
                previous=baseline(hunt,creature.id,values[index]if index>=0 else None)
                if previous is not None:
                    valid += min(row.kills, max((creature.kills_required or 0)-previous, 0))
                else:
                    valid_known = False
        kills = sum(row.kills for row in rows)
        items.append({'id': hunt.id, 'character_id': character_id, 'created_at': hunt.created_at,
            'content_hash': hunt.content_hash, 'spot_slug':hunt.spot_slug,'spot':spot_info(hunt.spot_slug), 'loot_items': [],
            **_creature_highlights(rows, creatures, bosses), 'summary': {
                **session_metrics(hunt.raw_text,duration), 'total_kills': kills, 'significant_kills': valid, 'significant_kills_known': valid_known,
                'duration_seconds': duration, 'kills_per_hour': _per_hour(kills, duration),
                'matched_creatures': matched, 'unmatched_creatures': len(rows)-matched,
                'looted_item_types': len(loot), 'looted_item_quantity': sum(item['amount'] for item in loot),
                'collected_gold': _collected_gold(loot)}})
    return {'items': items, 'total': total, 'page': page, 'page_size': page_size, 'comparison': comparison}


def _creature_highlights(rows, creatures, bosses):
    """Three species by actual hunt kills; reuse this page's parsed rows/catalogs."""
    counts, names = {}, {}
    for row in rows:
        if row.kills <= 0:
            continue
        key = normalize_name(row.name)
        counts[key] = counts.get(key, 0) + row.kills
        names.setdefault(key, row.name)
    ordered = sorted(counts, key=lambda key: (-counts[key], key))
    highlights = []
    for key in ordered[:3]:
        creature = creatures.get(key)
        boss = bosses.get(key) if creature is None else None
        target = creature or boss
        highlights.append({
            'name': target.name if target else names[key],
            'kills': counts[key],
            'image_url': target.image_url if target else None,
            'catalog': 'bestiary' if creature else 'bosstiary' if boss else None,
        })
    return {'top_creatures': highlights, 'additional_creatures': max(0, len(ordered)-3)}
