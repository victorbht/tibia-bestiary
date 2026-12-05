"""Animus unlocks are independent of Bestiary kills and Charm rewards."""
import json
import pytest
from sqlalchemy import text
from sqlmodel import SQLModel, create_engine, Session, select
from app import database
from app.models import BestiaryProgress, ProgressChange
from app.services.bestiary_service import animus_xp_bonus
from test_api import client
from test_online import online, headers

@pytest.mark.parametrize('count,expected',[(0,0),(1,2),(9,2),(10,2.1),(19,2.1),(20,2.2),(199,3.9),(200,4),(201,4),(900,4)])
def test_bonus(count,expected):
    assert animus_xp_bonus(count)==expected

def test_unlock_and_undo(client):
    path='/characters/1/bestiary'
    assert client.patch(path+'/1',json={'kills':0,'animus_mastery':True}).status_code==200
    row=next(r for r in client.get(path).json()['items'] if r['creature_id']==1)
    assert row['animus_mastery'] and row['animus_xp_bonus']==2
    assert row['kills']==0 and not row['completed'] and not row['echo_warden_completed']
    assert row['total_charm_points_earned']==0
    summary=client.get(path+'/dashboard').json()['summary']
    assert summary['animus_masteries']==1 and summary['animus_xp_bonus']==2
    client.patch(path+'/1',json={'kills':1001})
    assert next(r for r in client.get(path).json()['items'] if r['creature_id']==1)['animus_mastery']
    client.patch(path+'/1',json={'kills':1001,'animus_mastery':False})
    change=client.get('/characters/1/changes').json()['items'][0]
    assert client.post(f"/characters/1/changes/{change['id']}/undo").status_code==200
    assert next(r for r in client.get(path).json()['items'] if r['creature_id']==1)['animus_mastery']
    client.patch(path+'/2',json={'kills':3000})
    assert not next(r for r in client.get(path).json()['items'] if r['creature_id']==2)['animus_mastery']
    assert client.patch(path+'/1',json={'kills':0,'animus_mastery':'true'}).status_code==422

def test_migration(tmp_path,monkeypatch):
    engine=create_engine(f"sqlite:///{tmp_path/'legacy.db'}")
    SQLModel.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(text('ALTER TABLE bestiaryprogress DROP COLUMN animus_mastery'))
        conn.execute(text('INSERT INTO bestiaryprogress (character_id,creature_id,kills,echo_warden_completed,updated_at) VALUES (1,1,1300,1,CURRENT_TIMESTAMP)'))
    monkeypatch.setattr(database,'engine',engine);monkeypatch.setattr(database,'IS_POSTGRES',False)
    database.init_db();database.init_db()
    with Session(engine) as session:
        row=session.exec(select(BestiaryProgress)).one()
        assert row.kills==1300 and row.echo_warden_completed and not row.animus_mastery

def test_privacy_comparison_and_snapshot(online):
    path='/characters/1/bestiary/1'
    assert online.patch(path,headers=headers('bob'),json={'kills':0,'animus_mastery':True}).status_code==404
    online.patch(path,headers=headers(),json={'kills':0,'animus_mastery':True})
    for who,char in [('alice',1),('bob',2)]:
        online.patch(f'/online/characters/{char}/visibility',headers=headers(who),json={'public':True})
    rows=online.get('/online/profiles/1',headers=headers('bob')).json()['bestiary']
    assert rows[0]['animus_mastery'] and rows[0]['animus_xp_bonus']==2
    comparison=online.get('/online/profiles/2/compare?mine=1',headers=headers()).json()
    assert comparison['bestiary'][0]['my_animus'] and not comparison['bestiary'][0]['their_animus']
    snapshot={'schema_version':1,'source':'tibia-bestiary-tracker','exported_at':'2026-01-01T00:00:00Z','character':{'name':'Imported Animus'},'bestiary':{'items':rows}}
    preview=online.post('/online/imports/preview',headers=headers(),json=snapshot)
    assert preview.status_code==200,preview.text
    assert preview.json()['summary']['animus_masteries']==1
    imported=online.post('/online/imports/confirm',headers=headers(),json=snapshot)
    assert imported.status_code==200,imported.text
    char=imported.json()['character']['id']
    assert online.get(f'/characters/{char}/bestiary',headers=headers()).json()['items'][0]['animus_mastery']
    snapshot['character']['name']='Legacy Snapshot';del snapshot['bestiary']['items'][0]['animus_mastery']
    imported=online.post('/online/imports/confirm',headers=headers(),json=snapshot).json()
    char=imported['character']['id']
    assert not online.get(f'/characters/{char}/bestiary',headers=headers()).json()['items'][0]['animus_mastery']
    online.patch('/online/characters/1/visibility',headers=headers(),json={'public':False})
    assert online.get('/online/profiles/1',headers=headers('bob')).status_code==404

def test_legacy_undo(client):
    client.patch('/characters/1/bestiary/1',json={'kills':5})
    from app.main import app
    from app.database import get_session
    with next(app.dependency_overrides[get_session]()) as session:
        event=session.exec(select(ProgressChange).order_by(ProgressChange.id.desc())).first()
        changes=json.loads(event.changes_json)
        for change in changes:
            for side in ('before','after'):
                if change[side] is not None:change[side].pop('animus_mastery',None)
        event.changes_json=json.dumps(changes);event_id=event.id
        session.add(event);session.commit()
    response=client.post(f'/characters/1/changes/{event_id}/undo')
    assert response.status_code==200,response.text
