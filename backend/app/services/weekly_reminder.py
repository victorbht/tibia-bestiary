from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlmodel import Session, select
from app.models import Character, WeeklyReminder
from app.database import begin_character_write

RESET_ZONE = ZoneInfo("America/Sao_Paulo")
RESET_HOUR = 6


def weekly_reset(now: datetime | None = None) -> datetime:
    local = (now or datetime.now(timezone.utc)).astimezone(RESET_ZONE)
    monday = (local - timedelta(days=local.weekday())).replace(hour=RESET_HOUR, minute=0, second=0, microsecond=0)
    return monday if local >= monday else monday - timedelta(days=7)


def reminder_status(session: Session, owner_id: str, now: datetime | None = None) -> dict:
    reset = weekly_reset(now)
    state = session.get(WeeklyReminder, owner_id)
    has_characters = session.exec(select(Character.id).where(Character.owner_id == owner_id)).first() is not None
    acknowledged = bool(state and state.acknowledged_cycle == reset.date())
    return {"cycle_start": reset.date(), "reset_at": reset.isoformat(),
        "next_reset_at": (reset + timedelta(days=7)).isoformat(), "timezone": "America/Sao_Paulo",
        "due": has_characters and not acknowledged, "acknowledged": acknowledged}


def acknowledge_week(session: Session, owner_id: str, cycle, now: datetime | None = None) -> bool:
    begin_character_write(session)
    if cycle != weekly_reset(now).date():
        return False
    state = session.get(WeeklyReminder, owner_id) or WeeklyReminder(owner_id=owner_id)
    state.acknowledged_cycle = cycle
    session.add(state)
    session.commit()
    return True
