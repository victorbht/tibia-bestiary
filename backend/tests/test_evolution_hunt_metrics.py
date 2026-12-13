from datetime import datetime,timezone
from sqlmodel import select
from test_api import client,metrics_report
from app.main import app
from app.database import get_session
from app.models import HuntImport,Character


def test_evolution_sums_effective_xp_profit_and_undo_not_original_analyser(client):
    path='/characters/1/hunt-analyser/'
    for end,kills,raw,xp,loot,supplies in [('10:30:00',10,1000,1500,100,200),('11:00:00',18,5000,7500,500,300),('11:30:00',25,6000,9000,700,400)]:
        result=client.post(path+'import',json={'text':metrics_report(end,kills,raw,xp,loot,supplies)})
        assert result.status_code==200,result.text
    data=client.get('/characters/1/evolution').json()
    assert data['summary']['hunt_metrics']=={'xp_gain':{'total':9000,'known_hunts':3},'raw_xp_gain':{'total':6000,'known_hunts':3},'profit':{'total':300,'known_hunts':3}}
    assert data['week']['hunt_metrics']==data['summary']['hunt_metrics']
    change=client.get('/characters/1/changes').json()['items'][0]['id']
    assert client.post(f'/characters/1/changes/{change}/undo').status_code==200
    data=client.get('/characters/1/evolution').json()
    assert data['summary']['hunt_metrics']['xp_gain']['total']==7500
    assert data['summary']['hunt_metrics']['profit']['total']==200


def test_period_metrics_respect_local_week_missing_values_and_character_scope(client):
    sessions=app.dependency_overrides[get_session]();session=next(sessions)
    try:
        session.add(Character(id=2,name='Other'))
        for cid,stamp,text,hash_ in [
            (1,datetime(2026,12,7,2,30,tzinfo=timezone.utc),'XP Gain: 999\nBalance: 999','sunday'),
            (1,datetime(2026,12,7,3,30,tzinfo=timezone.utc),'Raw XP Gain: 100\nXP Gain: 150\nLoot: 10\nSupplies: 110','monday'),
            (1,datetime(2026,12,8,12,tzinfo=timezone.utc),'Killed Monsters:\n  1x bug','missing'),
            (1,datetime(2026,12,8,14,tzinfo=timezone.utc),'Raw XP Gain: 0\nXP Gain: 0\nBalance: 0','zero'),
            (2,datetime(2026,12,8,14,tzinfo=timezone.utc),'XP Gain: 888\nBalance: 888','other')]:
            session.add(HuntImport(character_id=cid,created_at=stamp,raw_text=text,content_hash=hash_))
        session.commit()
    finally:sessions.close()
    data=client.get('/characters/1/evolution?days=28&end=2026-12-08&tz=America/Sao_Paulo').json()
    assert data['week']['start']=='2026-12-07'and data['week']['hunts']==3
    assert data['week']['hunt_metrics']['xp_gain']=={'total':150,'known_hunts':2}
    assert data['week']['hunt_metrics']['profit']=={'total':-100,'known_hunts':2}
    assert data['summary']['hunt_metrics']['xp_gain']=={'total':1149,'known_hunts':3}
    assert data['days'][-1]['hunt_metrics']['xp_gain']=={'total':0,'known_hunts':1}
    assert data['days'][0]['hunt_metrics']['profit']=={'total':None,'known_hunts':0}
