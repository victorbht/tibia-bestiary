"""Daily hunt-goal streaks with dated goal rules; past targets cannot be lowered retroactively."""
from bisect import bisect_right
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlmodel import Session, select
from app.models import CharacterGoal, DailyGoalRule, HuntImport, BestiaryUpdate, Creature
from app.services.hunt_analyser import parse_hunt_analyser
from app.services.hunt_ledger import baseline

ZONE = ZoneInfo('America/Sao_Paulo')
MILESTONES = (3, 7, 14, 30, 100)


def today_local() -> date:
    return datetime.now(timezone.utc).astimezone(ZONE).date()


def _utc(value):
    return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc)


def set_streak_goal(session: Session, character_id: int, target: int, today: date | None = None):
    today = today or today_local()
    rules = session.exec(select(DailyGoalRule).where(DailyGoalRule.character_id == character_id)
        .order_by(DailyGoalRule.effective_day)).all()
    if not rules and target <= 0:
        return
    effective = today if not rules else today + timedelta(days=1)
    rule = session.get(DailyGoalRule, (character_id, effective)) or DailyGoalRule(character_id=character_id, effective_day=effective, target=target)
    rule.target = target
    session.add(rule)


def start_streak_tracking(session: Session, character_id: int):
    if session.exec(select(DailyGoalRule).where(DailyGoalRule.character_id == character_id)).first():
        return
    goal = session.get(CharacterGoal, character_id)
    if goal and goal.daily_valid_kills > 0:
        set_streak_goal(session, character_id, goal.daily_valid_kills)


def daily_hunt_totals(session: Session, character_id: int, start: date, end: date) -> dict[date, int]:
    """Same import baselines as daily valid-kill counters, capped per creature and hunt."""
    start_at = datetime.combine(start, time.min, ZONE).astimezone(timezone.utc)
    finish = datetime.combine(end + timedelta(days=1), time.min, ZONE).astimezone(timezone.utc)
    creatures = {' '.join(row.name.casefold().split()): row for row in session.exec(select(Creature)).all()}
    updates = session.exec(select(BestiaryUpdate).where(BestiaryUpdate.character_id == character_id,
        BestiaryUpdate.source == 'hunt_analyser').order_by(BestiaryUpdate.created_at, BestiaryUpdate.id)).all()
    baselines = {}
    for update in updates:
        times, previous = baselines.setdefault(update.creature_id, ([], []))
        times.append(_utc(update.created_at)); previous.append(update.previous_kills)
    totals = {}
    hunts = session.exec(select(HuntImport).where(HuntImport.character_id == character_id,
        HuntImport.created_at >= start_at, HuntImport.created_at < finish)).all()
    for hunt in hunts:
        day = _utc(hunt.created_at).astimezone(ZONE).date()
        kills = {}
        for row in parse_hunt_analyser(hunt.raw_text):
            name = ' '.join(row.name.casefold().split())
            kills[name] = kills.get(name, 0) + max(0, row.kills)
        for name, count in kills.items():
            creature = creatures.get(name)
            if not creature:
                continue
            times, previous = baselines.get(creature.id, ([], []))
            index = bisect_right(times, _utc(hunt.created_at)) - 1
            before=baseline(hunt,creature.id,previous[index]if index>=0 else None)
            if before is not None:
                totals[day] = totals.get(day, 0) + min(count, max(0, creature.kills_required - before))
    return totals


def streak_payload(session: Session, character_id: int, today: date | None = None, added_kills: int = 0) -> dict:
    today = today or today_local()
    rules = session.exec(select(DailyGoalRule).where(DailyGoalRule.character_id == character_id)
        .order_by(DailyGoalRule.effective_day)).all()
    goal = session.get(CharacterGoal, character_id)
    # Read-only hunt projections can virtually start a new sequence without writing a rule.
    if not rules and added_kills > 0 and goal and goal.daily_valid_kills > 0:
        rules = [DailyGoalRule(character_id=character_id, effective_day=today, target=goal.daily_valid_kills)]
    dates = [rule.effective_day for rule in rules]
    def target(day):
        index = bisect_right(dates, day) - 1
        return rules[index].target if index >= 0 else 0
    start = dates[0] if dates else today
    totals = daily_hunt_totals(session, character_id, start, today) if start <= today and rules else {}
    totals[today] = totals.get(today, 0) + max(0, added_kills)
    qualified = sorted(day for day, kills in totals.items() if target(day) > 0 and kills >= target(day))
    met = set(qualified)
    best = run = 0
    previous = None
    for day in qualified:
        run = run + 1 if previous and day == previous + timedelta(days=1) else 1
        best = max(best, run); previous = day
    anchor = today if today in met else today - timedelta(days=1)
    current = 0
    while anchor in met:
        current += 1; anchor -= timedelta(days=1)
    today_target = target(today) or (goal.daily_valid_kills if not rules and goal else 0)
    days = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        days.append({'date': day, 'valid_kills': totals.get(day, 0), 'target': target(day), 'met': day in met})
    future = next((rule for rule in rules if rule.effective_day > today), None)
    return {'current': current, 'best': best, 'timezone': 'America/Sao_Paulo', 'today': today,
        'today_valid_kills': totals[today], 'today_target': today_target, 'today_met': today in met,
        'remaining': max(0, today_target - totals[today]) if today_target else 0,
        'tracking_start': dates[0] if dates else None, 'days': days,
        'next_milestone': next((value for value in MILESTONES if value > best), None),
        'next_goal': {'effective_day': future.effective_day, 'target': future.target} if future else None}
