"""Batch personal observations for the planner, never inferred spawn composition."""
from bisect import bisect_right
from collections import defaultdict
from datetime import timezone
from sqlalchemy import func
from sqlmodel import Session, select
from app.models import BestiaryUpdate, Creature, HuntImport
from app.services.hunt_analyser import parse_hunt_analyser, parse_hunt_duration_seconds, parse_hunt_session_range
from app.services.hunt_service import normalize_name
from app.services.hunt_spots import session_metrics

SAMPLE_LIMIT = 10
MIN_RANKING_SESSIONS = 3


def _stamp(value):
    return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc).replace(tzinfo=None)


def _aggregate(rows, key):
    known = [row for row in rows if row[key] is not None]
    timed = [row for row in known if row['duration_seconds'] > 0]
    duration = sum(row['duration_seconds'] for row in timed)
    return {'total': sum(row[key] for row in known) if known else None,
            'known_sessions': len(known), 'timed_sessions': len(timed),
            'duration_seconds': duration,
            'per_hour': round(sum(row[key] for row in timed)*3600/duration) if duration else None}


def personal_performance(session: Session, character_id: int, pending_by_spot: dict[str, set[int]], *, hunts=None) -> dict:
    if not pending_by_spot:
        return {}
    bounded = hunts is None
    if bounded:
        # Partition only this character's confirmed associations, with a bounded sample per spot.
        ranked = select(HuntImport.id.label('hunt_id'), func.row_number().over(
            partition_by=HuntImport.spot_slug,
            order_by=(HuntImport.created_at.desc(), HuntImport.id.desc())).label('position')).where(
                HuntImport.character_id == character_id, HuntImport.spot_slug.in_(list(pending_by_spot))).subquery()
        hunts = session.exec(select(HuntImport).join(ranked, HuntImport.id == ranked.c.hunt_id)
            .where(ranked.c.position <= SAMPLE_LIMIT)
            .order_by(HuntImport.created_at.desc(), HuntImport.id.desc())).all()
    if not hunts:
        return {}
    creatures = {normalize_name(row.name): row for row in session.exec(select(Creature)).all()}
    parsed = {hunt.id: parse_hunt_analyser(hunt.raw_text) for hunt in hunts}
    ids = {creatures[normalize_name(row.name)].id for rows in parsed.values() for row in rows
           if normalize_name(row.name) in creatures}
    timeline = {}
    if ids:
        updates = session.exec(select(BestiaryUpdate.creature_id, BestiaryUpdate.previous_kills,
            BestiaryUpdate.created_at, BestiaryUpdate.id).where(
                BestiaryUpdate.character_id == character_id, BestiaryUpdate.creature_id.in_(ids),
                BestiaryUpdate.source == 'hunt_analyser',
                BestiaryUpdate.created_at <= max(hunt.created_at for hunt in hunts))
            .order_by(BestiaryUpdate.created_at, BestiaryUpdate.id)).all()
        for creature_id, before, stamp, _ in updates:
            times, values = timeline.setdefault(creature_id, ([], []))
            times.append(_stamp(stamp)); values.append(before)
    grouped = defaultdict(list)
    for hunt in hunts:
        duration = hunt.duration_seconds if hunt.analyser_data_json else (parse_hunt_duration_seconds(hunt.raw_text) or hunt.duration_seconds)
        metrics = session_metrics(hunt.raw_text, duration)
        valid, pending_valid = 0, 0
        known, pending_known = True, True
        for row in parsed[hunt.id]:
            creature = creatures.get(normalize_name(row.name))
            if not creature:
                continue
            times, values = timeline.get(creature.id, ([], []))
            index = bisect_right(times, _stamp(hunt.created_at))-1
            from app.services.hunt_ledger import baseline
            previous=baseline(hunt,creature.id,values[index]if index>=0 else None)
            if previous is None:
                known = False
                if creature.id in pending_by_spot[hunt.spot_slug]:
                    pending_known = False
                continue
            amount = min(row.kills, max((creature.kills_required or 0)-previous, 0))
            valid += amount
            if creature.id in pending_by_spot[hunt.spot_slug]:
                pending_valid += amount
        interval = parse_hunt_session_range(hunt.raw_text)
        recorded = hunt.created_at.replace(tzinfo=hunt.created_at.tzinfo or timezone.utc).isoformat()
        date = interval[1].isoformat() if interval else recorded
        grouped[hunt.spot_slug].append({'id': hunt.id, 'date': date, 'recorded_at': recorded,
            'session_data': metrics['session_data'], 'duration_seconds': duration,
            'valid_kills': valid if known else None,
            'pending_valid_kills': pending_valid if pending_known else None,
            'raw_xp_gain': metrics['raw_xp_gain'], 'profit': metrics['balance']})
    return {slug: {'sessions': len(rows), 'sample_limit': SAMPLE_LIMIT if bounded else None,
                   'min_ranking_sessions': MIN_RANKING_SESSIONS,
                   'samples': rows,
                   **{key: _aggregate(rows, key) for key in ('valid_kills','pending_valid_kills','raw_xp_gain','profit')}}
            for slug, rows in grouped.items()}
