import json
from datetime import datetime,timezone
from sqlmodel import select
import pytest
from test_hunt_transfer import client,online,headers,local_loot,db_run,destination,imported,preview,move,kills
from app.models import HuntImport,ProgressChange,BestiaryProgress,PawFurProgress
from app.services.hunt_overlap import stored_segments,grouped_counts


def report(count=100,start='10:00:00',end='12:00:00',**values):
    defaults={'Raw XP Gain':count*100,'XP Gain':count*150,'Loot':count*15,'Supplies':count*3,'Balance':count*12}
    defaults.update(values)
    return f'Session data: From 2026-12-18, {start} to 2026-12-18, {end}\n'+'\n'.join(f'{k}: {v}'for k,v in defaults.items())+f'\nKilled Monsters:\n {count}x dragon lord\nLooted Items:\n {count}x a gold coin'


def test_delta_removes_all_origin_kills_and_moves_only_new_progress_loot_metrics_time(client):
    destination()
    db_run(lambda s:s.add(BestiaryProgress(character_id=1,creature_id=1,kills=20,echo_warden_completed=True,animus_mastery=True)))
    hid=imported(client,body={'text':report()});other=imported(client,2,{'text':report(40,end='11:00:00')})
    original=db_run(lambda s:s.get(HuntImport,hid).created_at)
    p=preview(client,hid)
    assert p.status_code==200,p.text
    assert p.json()['difference']=={'fully_covered':False,'discounted_hunt_ids':[other],'discounted_kills':40,'transferred_kills':60,'duration_seconds':3600,'raw_xp_gain':6000,'xp_gain':9000,'loot':900,'supplies':180,'balance':720}
    assert kills(1)==120 and kills(2)==40
    assert move(client,hid).status_code==200
    assert kills(1)==20 and kills(2)==100
    detail=client.get(f'/characters/2/hunt-analyser/imports/{hid}').json()
    assert detail['summary']['xp_gain']==9000 and detail['summary']['balance']==720
    assert detail['summary']['duration_seconds']==3600 and detail['summary']['total_kills']==60
    assert detail['loot_items'][0]['amount']==60
    assert db_run(lambda s:s.get(HuntImport,hid).created_at)==original
    assert client.get(f'/characters/2/hunt-analyser/imports/{other}').json()['summary']['total_kills']==40
    audit=db_run(lambda s:s.exec(select(ProgressChange.changes_json).where(ProgressChange.kind=='hunt_transfer_out')).one())
    assert any(row['kind']=='hunt'and '100x dragon lord'in row['before']['raw_text']for row in json.loads(audit))


def test_multiple_sessions_and_gaps_are_subtracted_without_estimating_by_time(client):
    destination()
    hid=imported(client,body={'text':report(100,end='13:00:00')})
    first=imported(client,2,{'text':report(20,start='10:30:00',end='11:00:00')})
    second=imported(client,2,{'text':report(30,start='11:00:00',end='11:30:00')})
    p=preview(client,hid)
    assert p.status_code==200,p.text
    assert p.json()['difference']['discounted_hunt_ids']==[first,second]
    assert move(client,hid).status_code==200
    def saved(s):
        row=s.get(HuntImport,hid);return stored_segments(row),row.duration_seconds
    (_,intervals),duration=db_run(saved)
    assert [(a.hour,a.minute,b.hour,b.minute)for a,b in intervals]==[(10,0,10,30),(11,30,13,0)]
    assert duration==7200 and kills(2)==100
    # A future accumulated analyser subtracts all stored segments exactly once.
    later=imported(client,2,{'text':report(150,end='14:00:00')})
    assert kills(2)==150
    detail=client.get(f'/characters/2/hunt-analyser/imports/{later}').json()
    assert detail['summary']['total_kills']==50 and detail['summary']['duration_seconds']==3600


def test_edited_bestiary_bonus_and_corrected_loot_are_separate_from_raw_analyser_counters(client):
    destination()
    hid=imported(client,body={'text':report(),'adjustments':[{'name':'dragon lord','kills':120}],'loot_adjustments':[{'name':'a gold coin','amount':110}]})
    imported(client,2,{'text':report(40,end='11:00:00'),'adjustments':[{'name':'dragon lord','kills':45}],'loot_adjustments':[{'name':'a gold coin','amount':44}]})
    assert move(client,hid).status_code==200
    assert kills(1)==0 and kills(2)==120
    saved,raw=db_run(lambda s:(s.get(HuntImport,hid).raw_text,stored_segments(s.get(HuntImport,hid))[0]))
    assert grouped_counts(saved)['dragon lord'][1]==75
    assert grouped_counts(raw)['dragon lord'][1]==60
    detail=client.get(f'/characters/2/hunt-analyser/imports/{hid}').json()
    assert detail['loot_items'][0]['amount']==66
    later=imported(client,2,{'text':report(140,end='13:00:00')})
    assert kills(2)==160
    assert client.get(f'/characters/2/hunt-analyser/imports/{later}').json()['summary']['total_kills']==40


@pytest.mark.parametrize('timed',[False,True])
def test_fully_registered_hunt_only_corrects_origin_without_empty_or_duplicate_destination_record(client,timed):
    destination();text=report()if timed else'Killed Monsters:\n 100x dragon lord\nLooted Items:\n 100x a gold coin'
    hid=imported(client,body={'text':text});other=imported(client,2,{'text':text})
    p=preview(client,hid)
    assert p.status_code==200,p.text
    assert p.json()['difference']['fully_covered']and p.json()['difference']['transferred_kills']==0
    response=move(client,hid)
    assert response.status_code==200,response.text
    assert response.json()['fully_covered']
    assert kills(1)==0 and kills(2)==100
    assert db_run(lambda s:s.get(HuntImport,hid))is None
    assert client.get('/characters/2/hunt-analyser/history').json()['total']==1
    assert client.get(f'/characters/2/hunt-analyser/imports/{other}').json()['summary']['total_kills']==100
    assert len(db_run(lambda s:s.exec(select(ProgressChange).where(ProgressChange.kind.in_(['hunt_transfer_in','hunt_transfer_out']))).all()))==2


@pytest.mark.parametrize('target',[
    report(110,end='11:00:00'),
    report(40,end='11:00:00',**{'XP Gain':20000}),
    report(40,start='09:30:00',end='11:00:00'),
    report(40,end='12:00:00'),
    report(40,end='11:00:00').replace('40x a gold coin','101x a gold coin'),
])
def test_ambiguous_or_inconsistent_overlap_is_rejected_without_mutation(client,target):
    destination();hid=imported(client,body={'text':report()});imported(client,2,{'text':target})
    before=(kills(1),kills(2))
    response=preview(client,hid)
    assert response.status_code==409,response.text
    assert (kills(1),kills(2))==before
    assert db_run(lambda s:s.get(HuntImport,hid).character_id)==1


def test_mode_is_bound_to_preview_and_changed_destination_invalidates_difference(client):
    destination();hid=imported(client,body={'text':report()});other=imported(client,2,{'text':report(40,end='11:00:00')})
    p=preview(client,hid).json();url=f'/characters/1/hunt-analyser/imports/{hid}/transfer'
    body={'destination_character_id':2,'token':p['token']}
    assert client.post(url,json={**body,'overlap_mode':'distinct','confirm_distinct_sessions':True}).status_code==409
    assert client.patch(f'/characters/2/hunt-analyser/imports/{other}/items',json={'creature_id':1,'kills':41}).status_code==200
    assert client.post(url,json=body).status_code==409
    assert kills(1)==100 and kills(2)==41


def test_differential_failure_rolls_back_origin_destination_and_rewritten_report(client,monkeypatch):
    import app.services.hunt_transfer as service
    destination();hid=imported(client,body={'text':report()});imported(client,2,{'text':report(40,end='11:00:00')})
    p=preview(client,hid).json()
    def fail(*a,**kw):raise RuntimeError('Before audit commit')
    monkeypatch.setattr(service,'record_change',fail)
    with pytest.raises(RuntimeError):client.post(f'/characters/1/hunt-analyser/imports/{hid}/transfer',json={'destination_character_id':2,'token':p['token']})
    assert kills(1)==100 and kills(2)==40
    assert db_run(lambda s:s.get(HuntImport,hid).raw_text)==report()


def test_fully_covered_transfer_removes_wrong_character_challenge_score(online):
    from test_challenges import create,join,detail
    own=online.post('/characters',headers=headers(),json={'name':'Alice Delta Destination'}).json()['id']
    challenge=create(online);assert join(online,challenge,character=1).status_code==200
    text='Killed Monsters:\n 8x dragon'
    for cid in (1,own):assert online.post(f'/characters/{cid}/hunt-analyser/import',headers=headers(),json={'text':text}).status_code==200
    assert detail(online,challenge)['leaderboard'][0]['score']==8
    hid=online.get('/characters/1/hunt-analyser/history',headers=headers()).json()['items'][0]['id']
    url=f'/characters/1/hunt-analyser/imports/{hid}/transfer'
    p=online.post(url+'/preview',headers=headers(),json={'destination_character_id':own})
    assert p.status_code==200,p.text
    assert online.post(url,headers=headers(),json={'destination_character_id':own,'token':p.json()['token']}).status_code==200
    assert detail(online,challenge)['leaderboard'][0]['score']==0


def test_bosses_and_active_tasks_receive_only_the_difference_and_source_tasks_are_fully_unapplied(client):
    from app.models import BosstiaryProgress
    destination()
    client.patch('/characters/1/paw-and-fur/tasks/crocodile',json={'kills':298,'active':True})
    client.patch('/characters/2/paw-and-fur/tasks/crocodile',json={'kills':10,'active':True})
    total=report().replace('Looted Items:',' 8x crocodile\n 3x Scarlett Etzel\nLooted Items:')
    earlier=report(40,end='11:00:00').replace('Looted Items:',' 3x crocodile\n 1x Scarlett Etzel\nLooted Items:')
    hid=imported(client,body={'text':total,'paw_fur_updates':[{'task_slug':'crocodile','kills':8}]})
    imported(client,2,{'text':earlier,'paw_fur_updates':[{'task_slug':'crocodile','kills':3}]})
    p=preview(client,hid,include_paw_fur=True)
    assert p.status_code==200,p.text
    assert p.json()['source_paw_fur'][0]['kills']==2
    assert p.json()['destination_paw_fur'][0]['kills']==5
    assert move(client,hid,include_paw_fur=True).status_code==200
    def verify(s):
        for cid,task,boss in ((1,298,0),(2,18,3)):
            assert s.exec(select(PawFurProgress.kills).where(PawFurProgress.character_id==cid,PawFurProgress.task_slug=='crocodile')).one()==task
            assert s.exec(select(BosstiaryProgress.kills).where(BosstiaryProgress.character_id==cid,BosstiaryProgress.boss_id==1)).one()==boss
    db_run(verify)
    # The transferred row contains only its own delta, including task attribution.
    assert client.delete(f'/characters/2/hunt-analyser/imports/{hid}/rollback').status_code==200
    assert kills(2)==40
    assert db_run(lambda s:s.exec(select(PawFurProgress.kills).where(PawFurProgress.character_id==2,PawFurProgress.task_slug=='crocodile')).one())==13


def test_missing_metrics_are_not_estimated_from_kill_or_time_proportions(client):
    destination();hid=imported(client,body={'text':report()})
    previous=report(40,end='11:00:00').replace('XP Gain: 6000','Unrelated: 6000')
    imported(client,2,{'text':previous})
    p=preview(client,hid)
    assert p.status_code==200,p.text
    assert p.json()['difference']['xp_gain']is None
    assert move(client,hid).status_code==200
    assert client.get(f'/characters/2/hunt-analyser/imports/{hid}').json()['summary']['xp_gain']is None


def test_full_coverage_failure_rolls_back_deleted_source_record(client,monkeypatch):
    import app.services.hunt_transfer as service
    destination();hid=imported(client,body={'text':report()});imported(client,2,{'text':report()})
    p=preview(client,hid).json()
    def fail(*a,**kw):raise RuntimeError('Full coverage failure')
    monkeypatch.setattr(service,'record_change',fail)
    with pytest.raises(RuntimeError):client.post(f'/characters/1/hunt-analyser/imports/{hid}/transfer',json={'destination_character_id':2,'token':p['token']})
    assert kills(1)==100 and kills(2)==100
    assert db_run(lambda s:s.get(HuntImport,hid).character_id)==1


def test_full_coverage_with_missing_destination_metrics_does_not_discard_known_source_data(client):
    destination();hid=imported(client,body={'text':report()})
    imported(client,2,{'text':report().replace('XP Gain: 15000','Unknown: 15000')})
    response=preview(client,hid)
    assert response.status_code==409 and 'Faltam valores'in response.json()['detail']
    assert kills(1)==100 and kills(2)==100


def test_later_cumulative_snapshot_with_same_start_already_contains_entire_source_hunt(client):
    destination()
    source=report(370,start='15:44:30',end='16:36:37')
    target=report(581,start='15:44:30',end='17:08:52')
    hid=imported(client,body={'text':source});existing=imported(client,2,{'text':target})
    before=db_run(lambda s:(s.get(HuntImport,existing).raw_text,s.get(HuntImport,existing).loot_items_json,s.get(HuntImport,existing).duration_seconds,s.get(HuntImport,existing).progress_json))
    p=preview(client,hid)
    assert p.status_code==200,p.text
    assert p.json()['difference']['fully_covered']
    assert p.json()['difference']['discounted_hunt_ids']==[existing]
    assert p.json()['creatures'][0]['removed_kills']==370
    assert p.json()['creatures'][0]['added_kills']==0
    assert move(client,hid).status_code==200
    assert kills(1)==0 and kills(2)==581
    assert client.get('/characters/2/hunt-analyser/history').json()['total']==1
    after=db_run(lambda s:(s.get(HuntImport,existing).raw_text,s.get(HuntImport,existing).loot_items_json,s.get(HuntImport,existing).duration_seconds,s.get(HuntImport,existing).progress_json))
    assert before==after


@pytest.mark.parametrize('target',[
    report(581,start='15:40:00',end='17:08:52'),
    report(581,start='15:44:30',end='17:08:52').replace('581x dragon lord','369x dragon lord'),
    report(581,start='15:44:30',end='17:08:52').replace('581x a gold coin','369x a gold coin'),
    report(581,start='15:44:30',end='17:08:52',**{'XP Gain':100}),
    report(581,start='15:44:30',end='17:08:52').replace('XP Gain: 87150','Missing: 87150'),
])
def test_containment_without_matching_cumulative_start_and_counters_is_not_enough(client,target):
    destination();hid=imported(client,body={'text':report(370,start='15:44:30',end='16:36:37')})
    imported(client,2,{'text':target})
    before=(kills(1),kills(2))
    assert preview(client,hid).status_code==409
    assert before==(kills(1),kills(2))


def test_later_cumulative_profit_can_decrease_without_rejecting_verified_kills(client):
    destination()
    hid=imported(client,body={'text':report(370,start='15:44:30',end='16:36:37')})
    imported(client,2,{'text':report(581,start='15:44:30',end='17:08:52',**{'Supplies':10000,'Balance':-1285})})
    assert move(client,hid).status_code==200
    assert kills(1)==0 and kills(2)==581
