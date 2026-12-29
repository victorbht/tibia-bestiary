"""Bounded, read-only dashboard series over matched local calendar intervals."""
from bisect import bisect_right
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import HTTPException
from sqlalchemy import and_, or_
from sqlmodel import Session, select
from app.models import BestiaryUpdate, Creature, HuntImport
from app.services.hunt_analyser import parse_hunt_analyser
from app.services.hunt_ledger import baseline, read_ledger
from app.services.hunt_service import normalize_name
from app.services.hunt_spots import session_metrics


def _utc(value):
    return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc)


def _period(today, zone, finish):
    monday = today - timedelta(days=today.weekday())
    rows = []
    for i in range(7):
        day = monday + timedelta(days=i)
        future = day > today
        since = datetime.combine(day, time.min, zone).astimezone(timezone.utc) if not future else None
        until = min(datetime.combine(day + timedelta(days=1), time.min, zone).astimezone(timezone.utc), finish) if not future else None
        rows.append({'date': day.isoformat(), 'future': future, 'hunts': 0,
                     'since': since.isoformat() if since else None, 'until': until.isoformat() if until else None,
                     'valid_kills': None if future else 0, 'known': True,
                     'xp_gain': None if future else 0, 'xp_known': True,
                     'profit': None if future else 0, 'profit_known': True,
                     'xp_known_hunts': 0, 'profit_known_hunts': 0})
    return {'today': today.isoformat(), 'start': monday.isoformat(),
            'end': (monday + timedelta(days=6)).isoformat(), 'through_at': finish.isoformat(),
            'days': rows}, datetime.combine(monday, time.min, zone).astimezone(timezone.utc)


def _totals(period):
    rows = period['days']
    period['hunts'] = sum(row['hunts'] for row in rows)
    period['metrics'] = {}
    for key, known_key in [('valid_kills', 'known'), ('xp_gain', 'xp_known'), ('profit', 'profit_known')]:
        values = [row[key] for row in rows if row[key] is not None]
        period['metrics'][key] = {'total': sum(values) if values else None,
                                 'known': all(row[known_key] for row in rows)}
    period['total_valid_kills'] = period['metrics']['valid_kills']['total']
    period['known'] = period['metrics']['valid_kills']['known']
    return period


def weekly_kills(session: Session, character_id: int, tz: str, day: date | None = None, *, now=None):
    try:
        zone = ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(400, 'Fuso horário inválido.')
    local_now = _utc(now or datetime.now(timezone.utc)).astimezone(zone)
    today = day or local_now.date()
    try:
        # Normal requests compare the same local weekday AND time. Historical day
        # requests retain the complete-day boundary used by the existing endpoint.
        finish = (datetime.combine(today + timedelta(days=1), time.min, zone)
                  if day else local_now).astimezone(timezone.utc)
        previous_today = today - timedelta(days=7)
        previous_finish = (finish.astimezone(zone) - timedelta(days=7)).astimezone(timezone.utc)
        current, start = _period(today, zone, finish)
        previous, previous_start = _period(previous_today, zone, previous_finish)
    except (OverflowError, ValueError):
        raise HTTPException(400, 'Período semanal inválido.')
    bounds = [(current, start, finish), (previous, previous_start, previous_finish)]
    hunts = session.exec(select(HuntImport).where(HuntImport.character_id == character_id,
        or_(*[and_(HuntImport.created_at >= a, HuntImport.created_at < b) for _, a, b in bounds]))).all()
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
            for creature_id, previous_kills, at in updates:
                times, values = timeline.setdefault(creature_id, ([], []))
                times.append(_utc(at)); values.append(previous_kills)
        for hunt in hunts:
            stamp = _utc(hunt.created_at)
            period = next(period for period, a, b in bounds if a <= stamp < b)
            index = (stamp.astimezone(zone).date() - date.fromisoformat(period['start'])).days
            target = period['days'][index]
            target['hunts'] += 1
            metrics = session_metrics(hunt.raw_text, 0)
            for key, source, known_key in [('xp_gain', 'xp_gain', 'xp_known'), ('profit', 'balance', 'profit_known')]:
                value = metrics.get(source)
                count_key = 'xp_known_hunts' if key == 'xp_gain' else 'profit_known_hunts'
                if value is None:
                    target[known_key] = False
                    if not target[count_key]: target[key] = None
                else:
                    target[key] = (target[key] or 0) + value
                    target[count_key] += 1
            grouped = {}
            for kill in parsed[hunt.id]:
                name = normalize_name(kill.name)
                grouped[name] = grouped.get(name, 0) + max(0, kill.kills)
            for name, count in grouped.items():
                creature = creatures.get(name)
                if creature is None:
                    continue
                times, values = timeline.get(creature.id, ([], []))
                baseline_index = bisect_right(times, stamp) - 1
                before = baseline(hunt, creature.id, values[baseline_index] if baseline_index >= 0 else None)
                if type(before) is not int or before < 0:
                    target['known'] = False
                else:
                    target['valid_kills'] += min(count, max(0, creature.kills_required - before))
    # Days without hunts are true zeros. A day containing only missing metrics is
    # null; it must not silently become a zero when the week is aggregated.
    for period, _, _ in bounds:
        _totals(period)
        for key, known_key in [('xp_gain', 'xp_known'), ('profit', 'profit_known')]:
            known_hunts = sum(row['xp_known_hunts' if key == 'xp_gain' else 'profit_known_hunts'] for row in period['days'])
            if period['hunts'] and not known_hunts: period['metrics'][key]['total'] = None
    return {'timezone': tz, 'date_basis': 'imported_at', 'comparison': 'same_weekday_and_time_previous_week',
            **current, 'previous': previous}
