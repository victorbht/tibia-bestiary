from datetime import datetime, time, timedelta, timezone
from sqlmodel import select
from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import CharacterGoal, DailyGoalRule, HuntImport, BestiaryUpdate, BestiaryProgress
from app.services import streaks
BASE='/characters/1'


def seed(session, days, target=10, cid=1):
    session.add(DailyGoalRule(character_id=cid,effective_day=min(day for day,kills in days),target=target))
    session.add(CharacterGoal(character_id=cid,daily_valid_kills=target))
    total=0
    for index,(day,kills) in enumerate(days):
        stamp=datetime.combine(day,time(13),timezone.utc)
        session.add(BestiaryUpdate(character_id=cid,creature_id=1,previous_kills=total,new_kills=total+kills,difference=kills,source='hunt_analyser',created_at=stamp-timedelta(seconds=1)))
        session.add(HuntImport(character_id=cid,raw_text=f'Killed Monsters:\n{kills}x dragon',content_hash=f'seed-{cid}-{index}',created_at=stamp))
        total+=kills
    session.add(BestiaryProgress(character_id=cid,creature_id=1,kills=total));session.commit()


def test_pending_today_preserves_streak_then_missed_day_breaks_it(online):
    today=streaks.today_local()
    with next(app.dependency_overrides[get_session]()) as session:
        seed(session,[(today-timedelta(days=2),10),(today-timedelta(days=1),12)])
        pending=streaks.streak_payload(session,1,today)
        assert pending['current']==2 and pending['best']==2 and not pending['today_met']
        assert pending['remaining']==10
        missed=streaks.streak_payload(session,1,today+timedelta(days=1))
        assert missed['current']==0 and missed['best']==2
        projected=streaks.streak_payload(session,1,today,added_kills=10)
        assert projected['current']==3 and projected['best']==3 and projected['today_met']
        assert len(session.exec(select(HuntImport)).all())==2


def test_hunt_confirm_unlocks_streak_badge_and_breaking_keeps_record(online,monkeypatch):
    today=streaks.today_local()
    with next(app.dependency_overrides[get_session]()) as session:
        seed(session,[(today-timedelta(days=2),10),(today-timedelta(days=1),10)])
    text='Killed Monsters:\n10x dragon'
    predicted=online.post(BASE+'/hunt-analyser/impact',headers=headers(),json={'text':text}).json()
    assert 'streak_3' in {badge['id'] for badge in predicted['badges']}
    result=online.post(BASE+'/hunt-analyser/import',headers=headers(),json={'text':text})
    assert result.status_code==200,result.text
    assert 'streak_3' in {badge['id'] for badge in result.json()['impact']['badges']}
    actual=online.get(BASE+'/streak',headers=headers()).json()
    assert actual['current']==3 and actual['best']==3
    assert online.post(BASE+'/hunt-analyser/import',headers=headers(),json={'text':text}).status_code==409
    monkeypatch.setattr(streaks,'today_local',lambda:today+timedelta(days=2))
    assert online.get(BASE+'/streak',headers=headers()).json()['current']==0
    assert next(badge for badge in online.get('/online/achievements',headers=headers()).json()['items'] if badge['id']=='streak_3')['unlocked'] is True


def test_goal_changes_are_prospective_and_cannot_rewrite_previous_days(online):
    today=streaks.today_local()
    with next(app.dependency_overrides[get_session]()) as session:
        seed(session,[(today-timedelta(days=1),10),(today,5)])
    assert online.patch(BASE+'/goals',headers=headers(),json={'daily_valid_kills':1}).status_code==200
    payload=online.get(BASE+'/streak',headers=headers()).json()
    assert payload['today_target']==10 and not payload['today_met']
    assert payload['next_goal']['target']==1
    assert payload['next_goal']['effective_day']==(today+timedelta(days=1)).isoformat()
    assert payload['current']==1 and payload['best']==1
    online.patch(BASE+'/goals',headers=headers(),json={'weekly_valid_kills':100})
    online.patch(BASE+'/goals',headers=headers(),json={'daily_valid_kills':20})
    with next(app.dependency_overrides[get_session]()) as session:
        rules=session.exec(select(DailyGoalRule).order_by(DailyGoalRule.effective_day)).all()
        assert len(rules)==2 and rules[0].target==10 and rules[1].target==20


def test_no_goal_manual_kills_and_overkills_do_not_create_streak(online):
    assert online.get(BASE+'/streak',headers=headers()).json()['current']==0
    assert online.get(BASE+'/streak').status_code==401
    assert online.get(BASE+'/streak',headers=headers('bob')).status_code==404
    online.patch(BASE+'/bestiary/1',headers=headers(),json={'kills':1000})
    online.patch(BASE+'/goals',headers=headers(),json={'daily_valid_kills':1})
    assert online.post(BASE+'/hunt-analyser/import',headers=headers(),json={'text':'Killed Monsters:\n100x dragon'}).status_code==200
    assert online.get(BASE+'/streak',headers=headers()).json()['current']==0
    assert online.get(BASE+'/streak',headers=headers()).json()['today_valid_kills']==0


def test_account_and_public_badges_never_merge_partial_characters(online):
    today=streaks.today_local()
    other=online.post('/characters',headers=headers(),json={'name':'Other Alice'}).json()['id']
    with next(app.dependency_overrides[get_session]()) as session:
        seed(session,[(today-timedelta(days=2),10),(today-timedelta(days=1),10)],cid=1)
        seed(session,[(today,10)],cid=other)
    assert online.get('/online/achievements',headers=headers()).json()['metrics']['streak']==2
    assert online.get('/online/achievements',headers=headers('bob')).json()['metrics']['streak']==0
    online.patch('/online/characters/1/visibility',headers=headers(),json={'public':True})
    online.patch('/online/characters/1/badges-visibility',headers=headers(),json={'public':True})
    assert not any(badge['family']=='streak' for badge in online.get('/online/profiles/1',headers=headers('bob')).json()['badges']['items'])


def test_corrections_recompute_and_relock_invalidated_badge(online):
    today=streaks.today_local()
    with next(app.dependency_overrides[get_session]()) as session:
        seed(session,[(today-timedelta(days=2),10),(today-timedelta(days=1),10),(today,10)])
        hunt=session.exec(select(HuntImport).order_by(HuntImport.created_at.desc())).first()
        hunt.raw_text='Killed Monsters:\n1x dragon';session.add(hunt);session.commit()
    payload=online.get(BASE+'/streak',headers=headers()).json()
    assert payload['best']==2 and not payload['today_met']
    assert not next(row for row in online.get('/online/achievements',headers=headers()).json()['items'] if row['id']=='streak_3')['unlocked']


def test_new_valid_hunt_starts_existing_goal_and_character_cleanup(online):
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(CharacterGoal(character_id=1,daily_valid_kills=5));session.commit()
    assert online.get(BASE+'/streak',headers=headers()).json()['tracking_start'] is None
    assert online.post(BASE+'/hunt-analyser/import',headers=headers(),json={'text':'Killed Monsters:\n5x dragon'}).status_code==200
    after=online.get(BASE+'/streak',headers=headers()).json()
    assert after['current']==1 and after['today_met']
    assert after['tracking_start']==streaks.today_local().isoformat()
    assert online.delete(BASE,headers=headers()).status_code==200
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.exec(select(DailyGoalRule)).all()==[]


def test_all_five_milestones_use_best_streak_not_a_short_display_window(online):
    today=streaks.today_local()
    with next(app.dependency_overrides[get_session]()) as session:
        seed(session,[(today-timedelta(days=i),10) for i in range(99,-1,-1)])
    state=online.get(BASE+'/streak',headers=headers()).json()
    assert state['best']==100 and state['current']==100 and state['next_milestone'] is None
    badges=online.get('/online/achievements',headers=headers()).json()['items']
    assert {row['target'] for row in badges if row['family']=='streak' and row['unlocked']}=={3,7,14,30,100}
    assert {row['title'] for row in badges if row['family']=='streak'}=={'Primeira faísca','Chama da semana','Fogo persistente','Guardião da chama','Chama centenária'}


def test_sao_paulo_midnight_changes_day_assignment(online):
    today=streaks.today_local()
    with next(app.dependency_overrides[get_session]()) as session:
        seed(session,[(today-timedelta(days=1),10)])
        hunt=session.exec(select(HuntImport)).one()
        hunt.created_at=datetime.combine(today,time(2,59,59),timezone.utc)
        session.add(hunt);session.commit()
        assert streaks.streak_payload(session,1,today)['today_valid_kills']==0
        hunt.created_at=datetime.combine(today,time(3),timezone.utc)
        session.add(hunt);session.commit()
        state=streaks.streak_payload(session,1,today)
        assert state['today_valid_kills']==10 and state['today_met']


def test_multiple_hunts_in_one_day_count_only_as_one_streak_day(online):
    online.patch(BASE+'/goals',headers=headers(),json={'daily_valid_kills':10})
    for kills in (5,6):
        assert online.post(BASE+'/hunt-analyser/import',headers=headers(),json={'text':f'Killed Monsters:\n{kills}x dragon'}).status_code==200
    state=online.get(BASE+'/streak',headers=headers()).json()
    assert state['today_valid_kills']==11 and state['current']==1 and state['best']==1
