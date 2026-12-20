import json
from datetime import datetime,timedelta,timezone
import pytest
from sqlmodel import select
from test_api import client
from test_online import online,headers
from app.main import app
from app.database import get_session
from app.models import Character,HuntImport,BestiaryProgress,BosstiaryProgress,Creature,ProgressChange,PawFurProgress


def db_run(callback):
    sessions=app.dependency_overrides[get_session]();session=next(sessions)
    try:
        value=callback(session);session.commit();return value
    finally:sessions.close()


@pytest.fixture(autouse=True)
def local_loot(monkeypatch):
    import app.services.hunt_service as service
    monkeypatch.setattr(service,'_enrich_hunt_loot',lambda session,cid,items:items)


def destination():
    db_run(lambda s:s.add(Character(id=2,name='Destino',world='Yubra')))


def text(kills=20,boss=0,extra='',period=None):
    prefix=f'Session data: From {period[0]} to {period[1]}\n'if period else''
    return prefix+f'Session: 01:00h\nRaw XP Gain: 1000\nXP Gain: 1500\nLoot: 100\nSupplies: 20\nBalance: 80\nKilled Monsters:\n {kills}x dragon lord\n'+(f' {boss}x Scarlett Etzel\n'if boss else'')+extra+'\nLooted Items:\n 7x a gold coin'


def imported(client,cid=1,body=None):
    response=client.post(f'/characters/{cid}/hunt-analyser/import',json=body or{'text':text()})
    assert response.status_code==200,response.text
    return client.get(f'/characters/{cid}/hunt-analyser/history').json()['items'][0]['id']


def preview(client,hid,dest=2,**extra):
    return client.post(f'/characters/1/hunt-analyser/imports/{hid}/transfer/preview',json={'destination_character_id':dest,**extra})


def move(client,hid,**extra):
    result=preview(client,hid,**extra);assert result.status_code==200,result.text
    return client.post(f'/characters/1/hunt-analyser/imports/{hid}/transfer',json={'destination_character_id':2,'token':result.json()['token'],**extra})


def kills(cid,creature=1):
    return db_run(lambda s:s.exec(select(BestiaryProgress.kills).where(BestiaryProgress.character_id==cid,BestiaryProgress.creature_id==creature)).first())or 0


def test_transfer_preserves_session_identity_metadata_loot_flags_and_removes_original_kills(client):
    destination()
    db_run(lambda s:s.add_all([BestiaryProgress(character_id=1,creature_id=1,kills=90,echo_warden_completed=True,animus_mastery=True),BestiaryProgress(character_id=2,creature_id=1,kills=40)]))
    hid=imported(client,body={'text':text(20,boss=1)})
    def prepare(s):
        hunt=s.get(HuntImport,hid);hunt.loot_items_json='{"items": [], "edited": true}'
        hunt.created_at=datetime.now(timezone.utc)-timedelta(days=2)
        s.add(hunt);return {field:getattr(hunt,field)for field in ('id','raw_text','content_hash','loot_items_json','analyser_data_json','duration_seconds','spot_slug','created_at')}
    original=db_run(prepare)
    p=preview(client,hid);assert p.status_code==200,p.text
    assert p.json()['creatures'][0]['removed_kills']==20 and kills(1)==110
    response=move(client,hid);assert response.status_code==200,response.text
    assert kills(1)==90 and kills(2)==60
    def verify(s):
        hunt=s.get(HuntImport,hid)
        assert hunt.character_id==2
        for key,value in original.items():
            actual=getattr(hunt,key)
            if key=='created_at':assert actual.replace(tzinfo=None)==value.replace(tzinfo=None)
            else:assert actual==value
        old=s.exec(select(BestiaryProgress).where(BestiaryProgress.character_id==1,BestiaryProgress.creature_id==1)).one()
        new=s.exec(select(BestiaryProgress).where(BestiaryProgress.character_id==2,BestiaryProgress.creature_id==1)).one()
        assert old.echo_warden_completed and old.animus_mastery and not new.echo_warden_completed and not new.animus_mastery
        assert s.exec(select(BosstiaryProgress.kills).where(BosstiaryProgress.character_id==1,BosstiaryProgress.boss_id==1)).one()==0
        assert s.exec(select(BosstiaryProgress.kills).where(BosstiaryProgress.character_id==2,BosstiaryProgress.boss_id==1)).one()==1
        journals=s.exec(select(ProgressChange).where(ProgressChange.kind.in_(['hunt_transfer_in','hunt_transfer_out']))).all()
        assert len(journals)==2 and all(not e.reversible for e in journals)
    db_run(verify)
    assert client.get(f'/characters/1/hunt-analyser/imports/{hid}').status_code==404
    detail=client.get(f'/characters/2/hunt-analyser/imports/{hid}').json()
    assert detail['summary']['xp_gain']==1500 and detail['summary']['balance']==80 and detail['loot_items']==[]
    assert client.get('/characters/1/hunt-analyser/history').json()['total']==0


def test_transfer_recalculates_valid_kills_for_later_hunts_on_both_characters(client):
    destination()
    db_run(lambda s:setattr(s.get(Creature,1),'kills_required',50))
    hid=imported(client,body={'text':text(30)})
    other=imported(client,body={'text':text(40)})
    later=imported(client,2,{'text':text(40,extra=' 1x unknown mob')})
    assert move(client,hid).status_code==200
    assert kills(1)==40 and kills(2)==70
    assert client.get(f'/characters/1/hunt-analyser/imports/{other}').json()['summary']['significant_kills']==40
    assert client.get(f'/characters/2/hunt-analyser/imports/{hid}').json()['summary']['significant_kills']==30
    assert client.get(f'/characters/2/hunt-analyser/imports/{later}').json()['summary']['significant_kills']==20
    history=client.get('/characters/2/hunt-analyser/history').json()['items']
    assert sum(h['summary']['significant_kills']for h in history)==50
    from app.services.streaks import daily_hunt_totals,today_local
    assert db_run(lambda s:sum(daily_hunt_totals(s,2,today_local(),today_local()).values()))==50


def test_transfer_of_edited_hunt_keeps_later_additive_progress(client):
    destination();hid=imported(client)
    imported(client,body={'text':text(11)})
    response=client.patch(f'/characters/1/hunt-analyser/imports/{hid}/items',json={'creature_id':1,'kills':35})
    assert response.status_code==200
    assert move(client,hid).status_code==200
    assert kills(1)==11 and kills(2)==35


@pytest.mark.parametrize('kind',['same','missing','underflow','manual','missing_provenance'])
def test_unsafe_transfers_are_rejected_without_changing_characters(client,kind):
    destination()
    period=('2026-12-18, 10:00:00','2026-12-18, 11:00:00')
    hid=imported(client,body={'text':text(period=period)})
    target=2
    if kind=='same':target=1
    elif kind=='missing':target=999
    elif kind=='underflow':db_run(lambda s:setattr(s.exec(select(BestiaryProgress).where(BestiaryProgress.character_id==1,BestiaryProgress.creature_id==1)).one(),'kills',2))
    elif kind=='manual':client.patch('/characters/1/bestiary/1',json={'kills':123})
    elif kind=='missing_provenance':
        def erase(s):
            s.get(HuntImport,hid).progress_json='{}'
            for row in s.exec(select(ProgressChange)).all():s.delete(row)
        db_run(erase)
    before=(kills(1),kills(2))
    response=preview(client,hid,target)
    assert response.status_code in(404,409,422),response.text
    assert before==(kills(1),kills(2))and db_run(lambda s:s.get(HuntImport,hid).character_id)==1


def test_stale_confirmation_is_rejected_and_double_transfer_cannot_duplicate(client):
    destination();hid=imported(client);p=preview(client,hid).json()
    imported(client,2,{'text':text(3)})
    body={'destination_character_id':2,'token':p['token']}
    assert client.post(f'/characters/1/hunt-analyser/imports/{hid}/transfer',json=body).status_code==409
    assert kills(1)==20 and kills(2)==3
    assert move(client,hid).status_code==200
    assert client.post(f'/characters/1/hunt-analyser/imports/{hid}/transfer',json=body).status_code==404
    assert kills(1)==0 and kills(2)==23


def test_older_undo_cannot_restore_a_transferred_hunt_and_transfer_back_is_safe(client):
    destination();hid=imported(client)
    original=client.get('/characters/1/changes').json()['items'][0]['id']
    assert move(client,hid).status_code==200
    assert client.post(f'/characters/1/changes/{original}/undo').status_code==409
    p=client.post(f'/characters/2/hunt-analyser/imports/{hid}/transfer/preview',json={'destination_character_id':1})
    assert p.status_code==200,p.text
    r=client.post(f'/characters/2/hunt-analyser/imports/{hid}/transfer',json={'destination_character_id':1,'token':p.json()['token']})
    assert r.status_code==200,r.text
    assert kills(1)==20 and kills(2)==0
    assert db_run(lambda s:len(s.exec(select(HuntImport)).all()))==1


def test_touching_session_intervals_do_not_count_as_overlap(client):
    destination()
    hid=imported(client,body={'text':text(12,period=('2026-12-18, 10:00:00','2026-12-18, 11:00:00'))})
    imported(client,2,{'text':text(3,period=('2026-12-18, 11:00:00','2026-12-18, 12:00:00'))})
    assert move(client,hid).status_code==200
    assert kills(1)==0 and kills(2)==15


def test_old_session_keeps_its_day_for_daily_totals_and_evolution(client):
    destination();hid=imported(client)
    day=datetime.now(timezone.utc)-timedelta(days=3)
    db_run(lambda s:setattr(s.get(HuntImport,hid),'created_at',day))
    assert move(client,hid).status_code==200
    from app.services.streaks import daily_hunt_totals,ZONE,today_local
    from app.services.evolution import build_evolution
    old=day.astimezone(ZONE).date()
    assert db_run(lambda s:daily_hunt_totals(s,2,old,today_local())).get(old)==20
    assert sum(db_run(lambda s:daily_hunt_totals(s,1,old,today_local())).values())==0
    evolution=db_run(lambda s:build_evolution(s,2,7,'America/Sao_Paulo'))
    assert evolution['summary']['hunt_valid_kills']==20
    old_row=next(r for r in evolution['days']if r['date']==old.isoformat())
    assert old_row['hunt_valid_kills']==20 and old_row['hunts']==1


def test_legacy_hunt_recovers_exact_contribution_from_journal(client):
    destination();hid=imported(client)
    db_run(lambda s:setattr(s.get(HuntImport,hid),'progress_json','{}'))
    assert move(client,hid).status_code==200
    assert kills(1)==0 and kills(2)==20


@pytest.mark.parametrize('include_tasks',[False,True])
def test_task_contributions_are_removed_exactly_and_only_added_when_confirmed(client,include_tasks):
    destination()
    client.patch('/characters/1/paw-and-fur/tasks/crocodile',json={'kills':298,'active':True})
    client.patch('/characters/2/paw-and-fur/tasks/crocodile',json={'kills':10,'active':True})
    hid=imported(client,body={'text':text(extra=' 8x crocodile'),'paw_fur_updates':[{'task_slug':'crocodile','kills':8}]})
    p=preview(client,hid,include_paw_fur=include_tasks)
    assert p.status_code==200,p.text
    assert p.json()['source_paw_fur'][0]['kills']==2
    assert move(client,hid,include_paw_fur=include_tasks).status_code==200
    def task(s,cid):return s.exec(select(PawFurProgress).where(PawFurProgress.character_id==cid,PawFurProgress.task_slug=='crocodile')).one().kills
    assert db_run(lambda s:task(s,1))==298
    assert db_run(lambda s:task(s,2))==(18 if include_tasks else 10)
    if include_tasks:
        assert client.delete(f'/characters/2/hunt-analyser/imports/{hid}/rollback').status_code==200
        assert db_run(lambda s:task(s,2))==10


def test_task_reset_blocks_transfer_instead_of_debiting_a_new_task_cycle(client):
    destination();client.patch('/characters/1/paw-and-fur/tasks/crocodile',json={'kills':290,'active':True})
    hid=imported(client,body={'text':text(extra=' 10x crocodile'),'paw_fur_updates':[{'task_slug':'crocodile','kills':10}]})
    client.patch('/characters/1/paw-and-fur/tasks/crocodile',json={'kills':0,'completed_runs':1,'active':True})
    assert preview(client,hid).status_code==409
    assert kills(1)==20 and kills(2)==0


def test_failure_mid_transfer_rolls_back_both_sides_and_hunt(client,monkeypatch):
    destination();hid=imported(client);p=preview(client,hid).json()
    import app.services.hunt_transfer as service
    def fail(*a,**k):raise RuntimeError('Injected failure before commit')
    monkeypatch.setattr(service,'record_change',fail)
    with pytest.raises(RuntimeError):client.post(f'/characters/1/hunt-analyser/imports/{hid}/transfer',json={'destination_character_id':2,'token':p['token']})
    assert kills(1)==20 and kills(2)==0
    assert db_run(lambda s:s.get(HuntImport,hid).character_id)==1


def test_transfers_require_ownership_of_both_characters(online):
    response=online.post('/characters/1/hunt-analyser/import',headers=headers(),json={'text':'Killed Monsters:\n 4x dragon'})
    assert response.status_code==200,response.text
    hid=online.get('/characters/1/hunt-analyser/history',headers=headers()).json()['items'][0]['id']
    path=f'/characters/1/hunt-analyser/imports/{hid}/transfer/preview'
    assert online.post(path,headers=headers(),json={'destination_character_id':2}).status_code==404
    assert online.post(path,headers=headers('bob'),json={'destination_character_id':2}).status_code==404
    own=online.post('/characters',headers=headers(),json={'name':'Alice Second'}).json()['id']
    p=online.post(path,headers=headers(),json={'destination_character_id':own})
    assert p.status_code==200,p.text
    result=online.post(path.removesuffix('/preview'),headers=headers(),json={'destination_character_id':own,'token':p.json()['token']})
    assert result.status_code==200,result.text


def test_transferred_hunt_stops_scoring_at_origin_and_is_not_new_challenge_progress(online):
    from test_challenges import create,join,detail
    own=online.post('/characters',headers=headers(),json={'name':'Alice Destination'}).json()['id']
    first=create(online);second=create(online)
    assert join(online,first,character=1).status_code==200
    assert join(online,second,character=own).status_code==200
    assert online.post('/characters/1/hunt-analyser/import',headers=headers(),json={'text':'Killed Monsters:\n 8x dragon'}).status_code==200
    assert detail(online,first)['leaderboard'][0]['score']==8
    hid=online.get('/characters/1/hunt-analyser/history',headers=headers()).json()['items'][0]['id']
    url=f'/characters/1/hunt-analyser/imports/{hid}/transfer'
    p=online.post(url+'/preview',headers=headers(),json={'destination_character_id':own})
    assert p.status_code==200,p.text
    r=online.post(url,headers=headers(),json={'destination_character_id':own,'token':p.json()['token']})
    assert r.status_code==200,r.text
    assert detail(online,first)['leaderboard'][0]['score']==0
    assert detail(online,second)['leaderboard'][0]['score']==0


@pytest.mark.parametrize('period',[
    ('2026-12-18, 10:30:00','2026-12-18, 12:00:00'),
    ('2026-12-18, 10:00:00','2026-12-18, 11:00:00'),
    ('2026-12-18, 10:10:00','2026-12-18, 10:40:00'),
])
def test_distinct_overlapping_sessions_need_explicit_confirmation_and_keep_both_reports(client,period):
    destination()
    hid=imported(client,body={'text':text(20,boss=1,period=('2026-12-18, 10:00:00','2026-12-18, 11:00:00'))})
    other=imported(client,2,{'text':text(5,period=period)})
    before=db_run(lambda s:{h.id:(h.raw_text,h.loot_items_json,h.analyser_data_json,h.created_at)for h in s.exec(select(HuntImport)).all()})
    p=preview(client,hid,overlap_mode="distinct")
    assert p.status_code==200,p.text
    data=p.json()
    assert data['source_hunt']['id']==hid and data['source_hunt']['total_kills']==21
    assert [h['id']for h in data['overlapping_hunts']]==[other]
    assert data['overlapping_hunts'][0]['total_kills']==5
    assert data['overlapping_hunts'][0]['xp_gain']==1500
    assert data['overlapping_hunts'][0]['balance']==80
    body={'destination_character_id':2,'token':data['token'],'overlap_mode':'distinct'}
    url=f'/characters/1/hunt-analyser/imports/{hid}/transfer'
    assert client.post(url,json=body).status_code==409
    assert kills(1)==20 and kills(2)==5
    assert db_run(lambda s:s.get(HuntImport,hid).character_id)==1
    assert client.post(url,json={**body,'confirm_distinct_sessions':True}).status_code==200
    assert kills(1)==0 and kills(2)==25
    def verify(s):
        hunts=s.exec(select(HuntImport)).all()
        assert len(hunts)==2 and all(h.character_id==2 for h in hunts)
        for h in hunts:assert (h.raw_text,h.loot_items_json,h.analyser_data_json,h.created_at)==before[h.id]
        assert 'Sessões distintas confirmadas'in s.exec(select(ProgressChange).where(ProgressChange.kind=='hunt_transfer_in')).one().title
        assert s.exec(select(BosstiaryProgress).where(BosstiaryProgress.character_id==2)).one().kills==1
    db_run(verify)


def test_edited_copy_of_same_analyser_cannot_bypass_duplicate_guard(client):
    destination()
    report=text(20,period=('2026-12-18, 10:00:00','2026-12-18, 11:00:00'))
    hid=imported(client,body={'text':report})
    imported(client,2,{'text':report,'adjustments':[{'name':'dragon lord','kills':23}]})
    response=preview(client,hid,overlap_mode="distinct")
    assert response.status_code==409,response.text
    assert 'já está no destino'in response.json()['detail']
    assert kills(1)==20 and kills(2)==23


def test_new_destination_session_invalidates_accepted_overlap_preview(client):
    destination()
    hid=imported(client,body={'text':text(20,period=('2026-12-18, 10:00:00','2026-12-18, 11:00:00'))})
    imported(client,2,{'text':text(5,period=('2026-12-18, 10:30:00','2026-12-18, 11:30:00'))})
    p=preview(client,hid,overlap_mode="distinct").json()
    imported(client,2,{'text':text(3,period=('2026-12-18, 12:00:00','2026-12-18, 13:00:00'))})
    response=client.post(f'/characters/1/hunt-analyser/imports/{hid}/transfer',json={'destination_character_id':2,'token':p['token'],'confirm_distinct_sessions':True,'overlap_mode':'distinct'})
    assert response.status_code==409 and 'mudaram'in response.json()['detail']
    assert kills(1)==20 and kills(2)==8


def test_overlap_review_only_uses_effective_intervals_for_accumulated_reports(client):
    destination()
    # This report covers two hours, but only its second hour was applied.
    imported(client,2,{'text':text(3,period=('2026-12-18, 10:00:00','2026-12-18, 11:00:00'))})
    accumulated=imported(client,2,{'text':text(8,period=('2026-12-18, 10:00:00','2026-12-18, 12:00:00'))})
    hid=imported(client,body={'text':text(20,period=('2026-12-18, 11:30:00','2026-12-18, 12:30:00'))})
    p=preview(client,hid,overlap_mode="distinct")
    assert p.status_code==200,p.text
    conflicts=p.json()['overlapping_hunts']
    assert len(conflicts)==1 and conflicts[0]['id']==accumulated
    assert conflicts[0]['intervals']==[['2026-12-18T11:00:00','2026-12-18T12:00:00']]
    assert conflicts[0]['total_kills']==5
