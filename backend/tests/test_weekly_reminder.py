from datetime import date, datetime, timedelta, timezone
from sqlmodel import select
from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import WeeklyReminder
from app.services import weekly_reminder

BASE='/online/weekly-reminder'


def test_reset_uses_monday_6am_sao_paulo_not_browser_or_utc_midnight():
    cases=[('2026-11-30T08:59:59+00:00','2026-11-23'),('2026-11-30T09:00:00+00:00','2026-11-30'),
        ('2026-12-06T23:00:00+00:00','2026-11-30'),('2026-12-07T08:59:59+00:00','2026-11-30'),
        ('2026-12-07T09:00:00+00:00','2026-12-07')]
    for now,cycle in cases:
        reset=weekly_reminder.weekly_reset(datetime.fromisoformat(now))
        assert reset.date().isoformat()==cycle
        assert reset.hour==6 and reset.utcoffset()==timedelta(hours=-3)


def test_read_only_reminder_and_acknowledgement_are_private_persistent_and_idempotent(online,monkeypatch):
    now=[datetime(2026,11,30,6,tzinfo=weekly_reminder.RESET_ZONE)]
    monkeypatch.setattr(weekly_reminder,'weekly_reset',lambda *args:now[0])
    assert online.get(BASE).status_code==401
    for _ in range(2):
        status=online.get(BASE,headers=headers()).json()
        assert status['due'] is True
        assert status['cycle_start']=='2026-11-30'
        assert status['reset_at']=='2026-11-30T06:00:00-03:00'
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.exec(select(WeeklyReminder)).all()==[]
    for _ in range(2):
        assert online.post(BASE+'/acknowledge',headers=headers(),json={'cycle_start':'2026-11-30','owner_id':'bob-id'}).status_code==200
    assert online.get(BASE,headers=headers()).json()['due'] is False
    assert online.get(BASE,headers=headers('bob')).json()['due'] is True
    with next(app.dependency_overrides[get_session]()) as session:
        rows=session.exec(select(WeeklyReminder)).all()
        assert len(rows)==1 and rows[0].owner_id=='alice-id'
    now[0]+=timedelta(days=7)
    assert online.get(BASE,headers=headers()).json()['due'] is True
    assert online.post(BASE+'/acknowledge',headers=headers(),json={'cycle_start':'2026-11-30'}).status_code==409
    assert online.post(BASE+'/acknowledge',headers=headers(),json={'cycle_start':'2026-12-14'}).status_code==409
    assert online.get(BASE,headers=headers()).json()['due'] is True
    assert online.post(BASE+'/acknowledge',headers=headers(),json={'cycle_start':'2026-12-07'}).status_code==200
    assert online.get(BASE,headers=headers()).json()['due'] is False


def test_empty_account_does_not_interrupt_onboarding(online):
    assert online.delete('/characters/1',headers=headers()).status_code==200
    assert online.get(BASE,headers=headers()).json()['due'] is False
