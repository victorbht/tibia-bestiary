"""A bounded, read-only weekly view of the existing hunt ledger."""
from bisect import bisect_right
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import HTTPException
from sqlmodel import Session, select
from app.models import BestiaryUpdate, Creature, HuntImport
from app.services.hunt_analyser import parse_hunt_analyser
from app.services.hunt_ledger import baseline, read_ledger
from app.services.hunt_service import normalize_name


def _utc(value):
    return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc)


def weekly_kills(session: Session, character_id: int, tz: str, day: date | None = None):
    try:
        zone = ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(400, 'Fuso horário inválido.')
    today = day or datetime.now(timezone.utc).astimezone(zone).date()
    try:
        monday = today - timedelta(days=today.weekday())
        start = datetime.combine(monday, time.min, zone).astimezone(timezone.utc)
        finish = datetime.combine(today + timedelta(days=1), time.min, zone).astimezone(timezone.utc)
        sunday = monday + timedelta(days=6)
    except (OverflowError, ValueError):
        raise HTTPException(400, 'Período semanal inválido.')
    rows = {(monday + timedelta(days=i)).isoformat(): {'date': (monday + timedelta(days=i)).isoformat(),
        'valid_kills': 0 if monday + timedelta(days=i) <= today else None,
        'known': True, 'future': monday + timedelta(days=i) > today, 'hunts': 0} for i in range(7)}
    hunts = session.exec(select(HuntImport).where(HuntImport.character_id == character_id,
        HuntImport.created_at >= start, HuntImport.created_at < finish)).all()
    if hunts:
        creatures = {normalize_name(row.name): row for row in session.exec(select(Creature)).all()}
        parsed = {hunt.id: parse_hunt_analyser(hunt.raw_text) for hunt in hunts}
        legacy_ids = {creatures[normalize_name(row.name)].id for hunt in hunts if read_ledger(hunt) is None
            for row in parsed[hunt.id] if normalize_name(row.name) in creatures}
        timeline = {}
        if legacy_ids:
            updates = session.exec(select(BestiaryUpdate.creature_id, BestiaryUpdate.previous_kills,
                BestiaryUpdate.created_at).where(BestiaryUpdate.character_id == character_id,
                BestiaryUpdate.creature_id.in_(legacy_ids), BestiaryUpdate.source == 'hunt_analyser',
                BestiaryUpdate.created_at <= max(hunt.created_at for hunt in hunts))
                .order_by(BestiaryUpdate.created_at, BestiaryUpdate.id)).all()
            for creature_id, previous, at in updates:
                times, values = timeline.setdefault(creature_id, ([], []))
                times.append(_utc(at)); values.append(previous)
        for hunt in hunts:
            target = rows[_utc(hunt.created_at).astimezone(zone).date().isoformat()]
            target['hunts'] += 1
            grouped = {}
            for kill in parsed[hunt.id]:
                name = normalize_name(kill.name)
                grouped[name] = grouped.get(name, 0) + max(0, kill.kills)
            for name, count in grouped.items():
                creature = creatures.get(name)
                if creature is None:
                    continue
                times, values = timeline.get(creature.id, ([], []))
                index = bisect_right(times, _utc(hunt.created_at)) - 1
                previous = baseline(hunt, creature.id, values[index] if index >= 0 else None)
                if type(previous) is not int or previous < 0:
                    target['known'] = False
                else:
                    target['valid_kills'] += min(count, max(0, creature.kills_required - previous))
    values = list(rows.values())
    return {'timezone': tz, 'date_basis': 'imported_at', 'today': today.isoformat(), 'start': monday.isoformat(),
        'end': sunday.isoformat(), 'days': values,
        'total_valid_kills': sum(row['valid_kills'] or 0 for row in values),
        'known': all(row['known'] for row in values), 'hunts': sum(row['hunts'] for row in values)}
