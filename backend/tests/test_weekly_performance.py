from datetime import datetime,timedelta,timezone
from types import SimpleNamespace
import pytest
from test_online import online,headers
from test_api import client,metrics_report
from app.main import app
from app.database import get_session
from app.models import HuntImport,BestiaryUpdate
from app.services import weekly_performance


@pytest.fixture
def spots(monkeypatch):
    monkeypatch.setattr(weekly_performance,'available_spots',lambda:[SimpleNamespace(slug='confirmed',name='Confirmed Hunt'),SimpleNamespace(slug='older',name='Older Hunt')])


def insert(session,cid,stamp,kills,seconds,raw=None,profit=None,previous=0,slug='confirmed'):
    text=''
    if raw is not None:text+=f'Raw XP Gain: {raw}\n'
    if profit is not None:text+=f'Balance: {profit}\n'
    text+=f'Killed Monsters:\n  {kills}x dragon\n'
    hunt=HuntImport(character_id=cid,raw_text=text,content_hash=f'{cid}:{stamp}:{slug}',spot_slug=slug,created_at=stamp,duration_seconds=seconds,analyser_data_json='{}')
    session.add(hunt)
    if previous is not None:
        session.add(BestiaryUpdate(character_id=cid,creature_id=1,previous_kills=previous,new_kills=previous+kills,difference=kills,source='hunt_analyser',created_at=stamp-timedelta(seconds=1)))


def test_weekly_weighted_rates_equal_weekdays_missing_durations_and_scope(online,spots):
    with next(app.dependency_overrides[get_session]())as session:
        insert(session,1,datetime(2026,12,1,12,tzinfo=timezone.utc),4,3600,3600,-100)
        insert(session,1,datetime(2026,12,8,12,tzinfo=timezone.utc),10,1800,1800,-50,previous=4)
        insert(session,1,datetime(2026,12,8,13,tzinfo=timezone.utc),90,5400,16200,300,previous=14)
        insert(session,1,datetime(2026,12,8,14,tzinfo=timezone.utc),1,0,10000,999,previous=104)
        insert(session,1,datetime(2026,12,8,15,tzinfo=timezone.utc),1,3600,99999,99999,slug=None)
        insert(session,1,datetime(2026,12,8,16,tzinfo=timezone.utc),1,3600,99999,99999,slug='unavailable')
        # Wednesday is beyond the previous comparison's Tuesday cutoff.
        insert(session,1,datetime(2026,12,2,12,tzinfo=timezone.utc),1,3600,99999,99999)
        insert(session,2,datetime(2026,12,8,12,tzinfo=timezone.utc),1,3600,88888,88888)
        session.commit()
    result=online.get('/characters/1/hunt-performance/weekly?end=2026-12-08',headers=headers())
    assert result.status_code==200,result.text
    data=result.json();row=data['items'][0]
    assert data['periods']['current']['associated_sessions']==3 and data['periods']['current']['excluded_sessions']==2
    assert data['periods']['previous']['end']=='2026-12-01'and data['periods']['previous']['total_sessions']==1
    assert row['current']['duration_seconds']==7200 and row['current']['sessions']==3
    assert row['current']['raw_xp_gain']['total']==28000
    assert row['current']['raw_xp_gain']['per_hour']==9000 and row['current']['raw_xp_gain']['timed_sessions']==2
    assert row['current']['profit']['per_hour']==125 and row['current']['valid_kills']['per_hour']==50
    assert row['current']['complete_sessions']==2
    assert row['change']['profit']=={'delta':225,'percent':225.0}
    assert online.get('/characters/1/hunt-performance/weekly').status_code==401
    assert online.get('/characters/1/hunt-performance/weekly',headers=headers('bob')).status_code==404
    assert online.get('/characters/1/hunt-performance/weekly?tz=Bad/Zone',headers=headers()).status_code==400
    assert online.get('/characters/999/hunt-performance/weekly',headers=headers()).status_code==404


def test_missing_values_zero_negative_and_unmatched_period_are_not_invented(online,spots):
    with next(app.dependency_overrides[get_session]())as session:
        insert(session,1,datetime(2026,12,1,12,tzinfo=timezone.utc),1,3600,0,0,slug='older')
        # No historical baseline for the current creature: kills are unknown, not zero.
        insert(session,1,datetime(2026,12,8,12,tzinfo=timezone.utc),1,3600,None,-50,previous=None)
        # Remove all older creature updates so they cannot be used as a current baseline.
        from sqlmodel import delete
        session.exec(delete(BestiaryUpdate));session.commit()
    data=online.get('/characters/1/hunt-performance/weekly?end=2026-12-08',headers=headers()).json()
    rows={r['slug']:r for r in data['items']}
    assert rows['confirmed']['current']['raw_xp_gain']['total']is None
    assert rows['confirmed']['current']['valid_kills']['per_hour']is None
    assert rows['confirmed']['current']['profit']['per_hour']==-50
    assert rows['confirmed']['change']['profit']=={'delta':None,'percent':None}
    assert rows['older']['current']['sessions']==0 and rows['older']['previous']['raw_xp_gain']['per_hour']==0
    assert weekly_performance.change(10,0)=={'delta':10,'percent':None}


def test_weekly_reads_all_sessions_not_planner_ten_session_sample(online,spots):
    with next(app.dependency_overrides[get_session]())as session:
        for i in range(11):insert(session,1,datetime(2026,12,8,10,tzinfo=timezone.utc)+timedelta(minutes=i),1,60,100,0,previous=i)
        session.commit()
    row=online.get('/characters/1/hunt-performance/weekly?end=2026-12-08',headers=headers()).json()['items'][0]
    assert row['current']['sessions']==11 and row['current']['raw_xp_gain']['total']==1100
    assert row['current']['raw_xp_gain']['per_hour']==6000 and row['current']['valid_kills']['total']==11


def test_weekly_preserves_effective_overlap_metrics_and_local_date(client,monkeypatch):
    monkeypatch.setattr(weekly_performance,'available_spots',lambda:[SimpleNamespace(slug='confirmed',name='Confirmed')])
    from app.services import hunt_spots
    monkeypatch.setattr(hunt_spots,'available_spots',lambda:[SimpleNamespace(slug='confirmed',name='Confirmed',location='Test',source='source',access_notes='')])
    for end,kills,raw,xp,loot,supplies in [('10:30:00',10,1000,1500,100,200),('11:00:00',18,5000,7500,500,300)]:
        response=client.post('/characters/1/hunt-analyser/import',json={'text':metrics_report(end,kills,raw,xp,loot,supplies),'spot_slug':'confirmed'})
        assert response.status_code==200,response.text
    from sqlmodel import select
    with next(app.dependency_overrides[get_session]())as session:
        hunts=session.exec(select(HuntImport).order_by(HuntImport.id)).all()
        for i,h in enumerate(hunts):h.created_at=datetime(2026,12,7,2+i*2,30,tzinfo=timezone.utc);session.add(h)
        session.commit()
    data=client.get('/characters/1/hunt-performance/weekly?end=2026-12-07&tz=America/Sao_Paulo').json()
    row=data['items'][0]
    # First import is Sunday locally, outside both Monday-only windows; second is Monday.
    assert row['current']['sessions']==1
    assert row['current']['raw_xp_gain']['total']==4000 and row['current']['profit']['total']==300
