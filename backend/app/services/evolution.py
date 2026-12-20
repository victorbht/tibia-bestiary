import json
from bisect import bisect_right
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException
from sqlmodel import Session, select

from app.models import BestiaryProgress, BestiaryUpdate, Boss, BosstiaryProgress, CharacterGoal, Creature, HuntImport, ProgressChange
from app.services.bestiary_service import echo_warden_points
from app.services.bosstiary_service import boss_points_earned
from app.services.hunt_analyser import parse_hunt_analyser
from app.services.hunt_service import normalize_name
from app.services.hunt_spots import session_metrics

METRICS = ("valid_kills", "charm_points", "completed", "echo_wardens", "boss_points")


def utc(value: datetime) -> datetime:
    return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc)


def goal_payload(session: Session, character_id: int) -> dict:
    row = session.get(CharacterGoal, character_id)
    return {"daily_valid_kills": row.daily_valid_kills if row else 0,
            "weekly_valid_kills": row.weekly_valid_kills if row else 0, "configured": row is not None}


def _metrics(kind: str, key: int, state: dict | None, creatures: dict, bosses: dict) -> dict:
    values = dict.fromkeys(METRICS, 0)
    if state is None:
        return values
    kills = max(state.get("kills", 0), 0)
    if kind == "bestiary" and key in creatures:
        creature = creatures[key]
        completed = creature.kills_required > 0 and kills >= creature.kills_required
        echo = bool(state.get("echo_warden_completed", False))
        values.update(valid_kills=min(kills, max(creature.kills_required, 0)),
            completed=int(completed), echo_wardens=int(echo),
            charm_points=(creature.charm_points if completed else 0) + (echo_warden_points(creature) if echo else 0))
    elif kind == "bosstiary" and key in bosses:
        values["boss_points"] = boss_points_earned(kills, bosses[key])
    return values


HUNT_METRICS = {'xp_gain':'xp_gain','raw_xp_gain':'raw_xp_gain','profit':'balance'}


def empty_hunt_metrics():
    return {key:{'total':None,'known_hunts':0}for key in HUNT_METRICS}


def aggregate_hunt_metrics(rows):
    result=empty_hunt_metrics()
    for row in rows:
        for key in HUNT_METRICS:
            metric=row['hunt_metrics'][key]
            if metric['known_hunts']:
                result[key]['total']=(result[key]['total']or 0)+metric['total']
                result[key]['known_hunts']+=metric['known_hunts']
    return result


def build_evolution(session: Session, character_id: int, days: int, tz: str, end: date | None = None) -> dict:
    try:
        zone = ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(400, "Fuso horário inválido.")
    today = end or datetime.now(timezone.utc).astimezone(zone).date()
    start_day = today - timedelta(days=days - 1)
    start = datetime.combine(start_day, time.min, zone).astimezone(timezone.utc)
    finish = datetime.combine(today + timedelta(days=1), time.min, zone).astimezone(timezone.utc)
    by_day = {(start_day + timedelta(days=i)).isoformat(): {
        "date": (start_day + timedelta(days=i)).isoformat(), "hunt_valid_kills": 0, "hunts": 0, "hunt_metrics": empty_hunt_metrics(),
        **dict.fromkeys(METRICS, 0)} for i in range(days)}
    creatures = {row.id: row for row in session.exec(select(Creature)).all()}
    bosses = {row.id: row for row in session.exec(select(Boss)).all()}
    names = {normalize_name(row.name): row for row in creatures.values()}
    # Batch the original import baselines instead of rebuilding every hunt preview.
    updates = session.exec(select(BestiaryUpdate).where(BestiaryUpdate.character_id == character_id,
        BestiaryUpdate.source == "hunt_analyser").order_by(BestiaryUpdate.created_at, BestiaryUpdate.id)).all()
    imports_by_creature = {}
    for row in updates:
        bucket = imports_by_creature.setdefault(row.creature_id, ([], []))
        bucket[0].append(utc(row.created_at))
        bucket[1].append(row.previous_kills)
    hunts = session.exec(select(HuntImport).where(HuntImport.character_id == character_id,
        HuntImport.created_at >= start, HuntImport.created_at < finish)).all()
    for hunt in hunts:
        day = utc(hunt.created_at).astimezone(zone).date().isoformat()
        by_day[day]["hunts"] += 1
        # raw_text already contains the effective differential, never sum the original analyser_data_json.
        metrics=session_metrics(hunt.raw_text,hunt.duration_seconds)
        for key,source in HUNT_METRICS.items():
            value=metrics.get(source)
            if value is not None:
                target=by_day[day]['hunt_metrics'][key]
                target['total']=(target['total']or 0)+value
                target['known_hunts']+=1
        for kill in parse_hunt_analyser(hunt.raw_text):
            creature = names.get(normalize_name(kill.name))
            if creature is None:
                continue
            times, previous = imports_by_creature.get(creature.id, ([], []))
            index = bisect_right(times, utc(hunt.created_at)) - 1
            from app.services.hunt_ledger import baseline
            before=baseline(hunt,creature.id,previous[index]if index>=0 else None)
            if before is not None:
                by_day[day]["hunt_valid_kills"] += min(kill.kills, max(creature.kills_required - before, 0))

    current = dict.fromkeys(METRICS, 0)
    for model, kind, key in ((BestiaryProgress, "bestiary", "creature_id"), (BosstiaryProgress, "bosstiary", "boss_id")):
        for row in session.exec(select(model).where(model.character_id == character_id)).all():
            state = {"kills": row.kills, "echo_warden_completed": getattr(row, "echo_warden_completed", False)}
            for metric, value in _metrics(kind, getattr(row, key), state, creatures, bosses).items():
                current[metric] += value
    recorded = dict.fromkeys(METRICS, 0)
    events = session.exec(select(ProgressChange).where(ProgressChange.character_id == character_id)
        .order_by(ProgressChange.id)).all()
    for event in events:
        if event.kind == "baseline":
            continue
        delta = dict.fromkeys(METRICS, 0)
        for change in json.loads(event.changes_json):
            if change["kind"] not in ("bestiary", "bosstiary"):
                continue
            before = _metrics(change["kind"], change["key"], change["before"], creatures, bosses)
            after = _metrics(change["kind"], change["key"], change["after"], creatures, bosses)
            for metric in METRICS:
                delta[metric] += after[metric] - before[metric]
        for metric in METRICS:
            recorded[metric] += delta[metric]
        day = utc(event.created_at).astimezone(zone).date().isoformat()
        if day in by_day:
            for metric in METRICS:
                by_day[day][metric] += delta[metric]
    goals = goal_payload(session, character_id)
    rows = list(by_day.values())
    week_start = today - timedelta(days=today.weekday())
    week_kills = sum(row["hunt_valid_kills"] for row in rows if row["date"] >= week_start.isoformat())
    return {"days": rows, "timezone": tz, "start": start_day, "end": today, "goals": goals,
        "summary": {"hunt_valid_kills": sum(row["hunt_valid_kills"] for row in rows),
            "hunts": sum(row["hunts"] for row in rows), "hunt_metrics": aggregate_hunt_metrics(rows),
            "active_days": sum(row["hunts"] > 0 for row in rows),
            "goal_days": sum(row["hunt_valid_kills"] >= goals["daily_valid_kills"] for row in rows) if goals["daily_valid_kills"] > 0 else 0,
            "growth": {metric: sum(row[metric] for row in rows) for metric in METRICS}},
        "week": {"start": week_start, "end": week_start + timedelta(days=6), "valid_kills": week_kills,
            "hunts": sum(row["hunts"] for row in rows if row["date"] >= week_start.isoformat()),
            "hunt_metrics": aggregate_hunt_metrics([row for row in rows if row["date"] >= week_start.isoformat()])},
        "current": current, "baseline": {metric: current[metric] - recorded[metric] for metric in METRICS},
        "since_baseline": recorded, "tracking_started_at": utc(events[0].created_at).isoformat() if events else None,
        "baseline_kind": "offline_import" if any(row.kind == "baseline" for row in events) else "tracking_start"}
