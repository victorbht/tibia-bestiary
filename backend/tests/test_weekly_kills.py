import json
from datetime import date, datetime, timedelta, timezone
from sqlalchemy import event
from test_online import online, headers
from test_api import client, metrics_report
from app.database import get_session
from app.main import app
from app.models import BestiaryProgress, BestiaryUpdate, Creature, HuntImport
from app.services.weekly_kills import weekly_kills

BASE='/characters/1/hunt-analyser/weekly-kills'


def add(session,at,count=10,previous=0,cid=1,legacy=False,text=None):
    ledger={'version':1,'bestiary':{'1':{'previous_kills':previous,'kills':count}},'bosstiary':{},'paw_fur':{}}
    row=HuntImport(character_id=cid,created_at=at,raw_text=text or f'Killed Monsters:\n {count}x dragon',
        content_hash=f'{cid}:{at}:{count}',progress_json='{}' if legacy else json.dumps(ledger))
    session.add(row)
    return row


def test_week_days_caps_and_local_boundaries_ignore_other_characters_and_future(online):
    monday=datetime(2026,12,7,3,tzinfo=timezone.utc)
    with next(app.dependency_overrides[get_session]())as session:
        add(session,monday-timedelta(seconds=1),999)
        add(session,monday,40,990,text='Killed Monsters:\n 20x dragon\n 20x dragon\n 100x Scarlett Etzel\n 30x unknown')
        add(session,monday+timedelta(days=1),100,1000)
        add(session,monday+timedelta(days=2),999)
        add(session,monday,999,cid=2)
        session.add(BestiaryProgress(character_id=1,creature_id=1,kills=9999));session.commit()
    response=online.get(BASE,params={'day':'2026-12-08','tz':'America/Sao_Paulo'},headers=headers())
    assert response.status_code==200,response.text
    data=response.json()
    assert data['start']=='2026-12-07'and data['end']=='2026-12-13'
    assert data['total_valid_kills']==10 and data['hunts']==2 and data['known']
    assert len(data['days'])==7 and data['days'][0]['valid_kills']==10 and data['days'][1]['valid_kills']==0
    assert all(row['future']and row['valid_kills']is None and row['hunts']==0 for row in data['days'][2:])
    assert online.get(BASE,headers=headers('bob')).status_code==404
    assert online.get(BASE).status_code==401


def test_unknown_legacy_baselines_are_partial_not_zero_activity(online):
    at=datetime(2026,12,7,12,tzinfo=timezone.utc)
    with next(app.dependency_overrides[get_session]())as session:
        add(session,at,7,legacy=True)
        add(session,at+timedelta(hours=1),3,20)
        session.commit()
    data=online.get(BASE,params={'day':'2026-12-07','tz':'UTC'},headers=headers()).json()
    assert data['total_valid_kills']==3 and not data['known']
    assert data['days'][0]['hunts']==2 and data['days'][0]['known']is False


def test_legacy_journal_and_modern_ledger_never_infer_missing_saved_rows(online):
    at=datetime(2026,12,7,12,tzinfo=timezone.utc)
    with next(app.dependency_overrides[get_session]())as session:
        session.add(BestiaryUpdate(character_id=1,creature_id=1,previous_kills=995,new_kills=1005,difference=10,source='hunt_analyser',created_at=at-timedelta(seconds=1)))
        add(session,at,10,legacy=True)
        row=add(session,at+timedelta(hours=1),10);row.progress_json=json.dumps({'version':1,'bestiary':{},'bosstiary':{},'paw_fur':{}})
        session.commit()
    data=online.get(BASE,params={'day':'2026-12-07','tz':'UTC'},headers=headers()).json()
    assert data['total_valid_kills']==5 and not data['known']


def test_empty_cross_year_week_and_invalid_inputs(online):
    data=online.get(BASE,params={'day':'2027-01-01','tz':'UTC'},headers=headers()).json()
    assert data['start']=='2026-12-28'and data['end']=='2027-01-03'
    assert data['known']and data['total_valid_kills']==0 and data['hunts']==0
    assert len([row for row in data['days']if not row['future']])==5
    assert online.get(BASE,params={'tz':'Not/AZone'},headers=headers()).status_code==400
    assert online.get(BASE,params={'day':'2026-02-31'},headers=headers()).status_code==422
    assert online.get(BASE,params={'day':'9999-12-31','tz':'UTC'},headers=headers()).status_code==400


def test_dst_end_uses_calendar_boundaries_and_read_queries_stay_batched(online):
    with next(app.dependency_overrides[get_session]())as session:
        for i in range(20):add(session,datetime(2026,11,2,4,30,tzinfo=timezone.utc)+timedelta(seconds=i),1,i)
        add(session,datetime(2026,11,2,5,tzinfo=timezone.utc),50)
        session.commit();queries=[];engine=session.get_bind()
        def record(conn,cursor,statement,parameters,context,many):queries.append(statement)
        event.listen(engine,'before_cursor_execute',record)
        try:data=weekly_kills(session,1,'America/New_York',date(2026,11,1))
        finally:event.remove(engine,'before_cursor_execute',record)
        assert data['total_valid_kills']==20 and data['days'][-1]['valid_kills']==20
        assert len(queries)==2 and not any('bestiaryupdate' in query.lower()for query in queries)


def test_differential_import_and_undo_refresh_week_without_double_counting(client):
    for end,kills in [('10:30:00',10),('11:00:00',18)]:
        result=client.post('/characters/1/hunt-analyser/import',json={'text':metrics_report(end,kills,1000,1500,500,100)})
        assert result.status_code==200,result.text
    assert client.get(BASE,params={'tz':'UTC'}).json()['total_valid_kills']==18
    change=client.get('/characters/1/changes').json()['items'][0]['id']
    assert client.post(f'/characters/1/changes/{change}/undo').status_code==200
    assert client.get(BASE,params={'tz':'UTC'}).json()['total_valid_kills']==10


def test_weekly_metrics_match_local_weekday_and_time_and_include_unassociated_hunts(online):
    now=datetime(2026,12,9,15,tzinfo=timezone.utc)  # Wednesday at noon in Sao Paulo.
    with next(app.dependency_overrides[get_session]())as session:
        for at,xp,profit in [(now-timedelta(days=7,minutes=1),100,-50),(now-timedelta(minutes=1),200,25)]:
            add(session,at,5,text=f'Raw XP Gain: 99999\nXP Gain: {xp}\nBalance: {profit}\nKilled Monsters:\n 5x dragon')
        # Later on the same previous weekday must not inflate the comparison.
        add(session,now-timedelta(days=7)+timedelta(seconds=1),999,text='XP Gain: 99999\nBalance: 99999')
        add(session,now+timedelta(seconds=1),999,text='XP Gain: 99999\nBalance: 99999')
        add(session,now-timedelta(minutes=2),999,cid=2,text='XP Gain: 99999\nBalance: 99999')
        session.commit()
        data=weekly_kills(session,1,'America/Sao_Paulo',now=now)
    assert data['hunts']==1 and data['previous']['hunts']==1
    assert data['metrics']['xp_gain']=={'total':200,'known':True}
    assert data['metrics']['profit']=={'total':25,'known':True}
    assert data['previous']['metrics']['xp_gain']=={'total':100,'known':True}
    assert data['previous']['metrics']['profit']=={'total':-50,'known':True}
    assert data['previous']['today']=='2026-12-02'
    assert data['through_at']=='2026-12-09T15:00:00+00:00'
    assert data['days'][2]['xp_gain']==200
    assert data['days'][3]['xp_gain']is None


def test_metrics_keep_missing_zero_negative_and_partial_data_distinct(online):
    at=datetime(2026,12,7,12,tzinfo=timezone.utc)
    with next(app.dependency_overrides[get_session]())as session:
        add(session,at,1,text='XP Gain: -1\nKilled Monsters:\n 1x dragon')
        session.commit()
        data=weekly_kills(session,1,'UTC',date(2026,12,9))
        assert data['metrics']['xp_gain']=={'total':None,'known':False}
        assert data['metrics']['profit']=={'total':None,'known':False}
        assert data['days'][0]['xp_gain']is None
        add(session,at+timedelta(minutes=1),1,text='XP Gain: 0\nLoot: 0\nSupplies: 20\nKilled Monsters:\n 1x dragon')
        session.commit()
        data=weekly_kills(session,1,'UTC',date(2026,12,9))
        assert data['metrics']['xp_gain']=={'total':0,'known':False}
        assert data['metrics']['profit']=={'total':-20,'known':False}
        assert data['days'][0]['xp_gain']==0
        assert data['days'][1]['xp_gain']==0 and data['days'][1]['xp_known']
        assert data['previous']['metrics']['profit']=={'total':0,'known':True}
        assert data['previous']['hunts']==0


def test_previous_comparison_matches_wall_clock_across_dst_and_year(online):
    now=datetime(2027,1,1,15,tzinfo=timezone.utc)
    with next(app.dependency_overrides[get_session]())as session:
        data=weekly_kills(session,1,'UTC',now=now)
        assert data['start']=='2026-12-28' and data['previous']['start']=='2026-12-21'
        # New York is UTC-5 on Nov 1, UTC-4 the preceding week.
        now=datetime(2026,11,1,17,tzinfo=timezone.utc)
        add(session,datetime(2026,10,25,15,59,tzinfo=timezone.utc),3)
        add(session,datetime(2026,10,25,16,1,tzinfo=timezone.utc),999)
        session.commit()
        data=weekly_kills(session,1,'America/New_York',now=now)
        assert data['previous']['through_at']=='2026-10-25T16:00:00+00:00'
        assert data['previous']['total_valid_kills']==3


def test_effective_xp_and_profit_follow_differential_import_and_undo(client):
    for end,kills,raw,xp,loot,supplies in [('10:30:00',10,1000,1500,100,200),('11:00:00',18,5000,7500,500,300)]:
        result=client.post('/characters/1/hunt-analyser/import',json={'text':metrics_report(end,kills,raw,xp,loot,supplies)})
        assert result.status_code==200,result.text
    data=client.get(BASE,params={'tz':'UTC'}).json()
    assert data['metrics']['xp_gain']=={'total':7500,'known':True}
    assert data['metrics']['profit']=={'total':200,'known':True}
    change=client.get('/characters/1/changes').json()['items'][0]['id']
    assert client.post(f'/characters/1/changes/{change}/undo').status_code==200
    data=client.get(BASE,params={'tz':'UTC'}).json()
    assert data['metrics']['xp_gain']['total']==1500 and data['metrics']['profit']['total']==-100


def test_day_drilldown_bounds_match_history_all_spots_and_same_local_snapshot(online):
    now=datetime(2026,12,9,15,tzinfo=timezone.utc)
    with next(app.dependency_overrides[get_session]())as session:
        add(session,datetime(2026,12,8,2,59,tzinfo=timezone.utc),9)
        add(session,datetime(2026,12,8,3,tzinfo=timezone.utc),3,text='XP Gain: 100\nBalance: -20\nKilled Monsters:\n 3x dragon')
        add(session,datetime(2026,12,9,2,59,tzinfo=timezone.utc),4,text='XP Gain: 200\nBalance: 30\nKilled Monsters:\n 4x dragon')
        add(session,datetime(2026,12,9,3,tzinfo=timezone.utc),5)
        add(session,now+timedelta(seconds=1),99)
        session.commit();data=weekly_kills(session,1,'America/Sao_Paulo',now=now)
    row=data['days'][1]
    assert row['since']=='2026-12-08T03:00:00+00:00' and row['until']=='2026-12-09T03:00:00+00:00'
    history=online.get('/characters/1/hunt-analyser/history',headers=headers(),params={'since':row['since'],'until':row['until']}).json()
    assert history['total']==row['hunts']==2
    assert row['valid_kills']==7 and row['xp_gain']==300 and row['profit']==10
    assert data['days'][2]['until']==now.isoformat()
    assert data['days'][3]['since']is None and data['days'][3]['until']is None


def test_day_drilldown_handles_23_and_25_hour_days(online):
    with next(app.dependency_overrides[get_session]())as session:
        for day,hours in [(date(2026,3,8),23),(date(2026,11,1),25)]:
            data=weekly_kills(session,1,'America/New_York',day)
            row=data['days'][-1]
            assert datetime.fromisoformat(row['until'])-datetime.fromisoformat(row['since'])==timedelta(hours=hours)
