from datetime import datetime,timezone,timedelta
import json
import pytest
from sqlmodel import select
from test_online import online,headers
from app.main import app
from app.database import get_session
from app.models import Character,Creature,CharacterPlanning,WorldBoardReport,QuestProgress
from app.services.planning import talisman_info,talisman_step,charm_totals
from app.services.world_board import period
P='/characters/1/planning'

def test_talisman_costs_boundaries_and_maximum():
    assert [talisman_step('damage',n)for n in [0,14,15,54,55]]==[5,173,175,253,259]
    info=talisman_info(dict(damage=355,life=355,loot=355,bestiary=95,slots=4))
    assert info['invested']==1127140
    assert [b['bonus']for b in info['bonuses']]==[50,50,50,100]
    assert all(b['next_cost']is None for b in info['bonuses'])

def test_bounty_balance_atomic_upgrade_and_stale_requests(online):
    assert online.get(P+'/bounties').status_code==401
    assert online.get(P+'/bounties',headers=headers('bob')).status_code==404
    response=online.post(P+'/bounties/actions',headers=headers(),json={'revision':0,'action':'credit','amount':10})
    assert response.status_code==200,response.text
    response=online.post(P+'/bounties/actions',headers=headers(),json={'revision':1,'action':'upgrade','bonus':'damage'})
    assert response.status_code==200 and response.json()['data']['balance']==5 and response.json()['data']['damage']==1
    assert online.post(P+'/bounties/actions',headers=headers(),json={'revision':1,'action':'credit','amount':5}).status_code==409
    assert online.post(P+'/bounties/actions',headers=headers(),json={'revision':2,'action':'upgrade','bonus':'damage'}).status_code==422
    assert online.post(P+'/bounties/actions',headers=headers(),json={'revision':2,'action':'debit','amount':6}).status_code==422
    assert online.get(P+'/bounties',headers=headers()).json()['data']['balance']==5
    assert online.get('/characters/2/planning/bounties',headers=headers('bob')).json()['data']['balance']==0

@pytest.mark.parametrize('amount',[True,-1,0,1.5,1000000001])
def test_invalid_points(online,amount):
    assert online.post(P+'/bounties/actions',headers=headers(),json={'revision':0,'action':'credit','amount':amount}).status_code==422

def test_snapshot_does_not_double_charge_and_cleanup(online):
    payload=dict(revision=0,balance=20,damage=15,life=0,loot=0,bestiary=0,slots=2)
    result=online.put(P+'/bounties',headers=headers(),json=payload)
    assert result.status_code==200 and result.json()['data']['balance']==20
    assert online.put(P+'/bounties',headers=headers(),json=dict(payload,revision=1,damage=356)).status_code==422
    assert online.delete('/characters/1',headers=headers()).status_code==200
    with next(app.dependency_overrides[get_session]())as s:assert s.exec(select(CharacterPlanning)).all()==[]

def test_charms_currencies_and_cumulative_cost(online):
    totals=charm_totals({'major':{'Freeze':2},'minor':{'Gut':2},'promotion_echoes':100},1000)
    assert totals==dict(major_cost=800,major_earned=1000,major_remaining=200,minor_earned=250,minor_cost=250,minor_remaining=0)
    result=online.put(P+'/charms',headers=headers(),json={'revision':0,'major':{'Freeze':2},'minor':{'Gut':2},'promotion_echoes':100})
    assert result.status_code==200,result.text
    assert result.json()['totals']['major_remaining']==-800 # future plan allowed, not a purchase
    assert online.put(P+'/charms',headers=headers(),json={'revision':1,'major':{'Unknown':1}}).status_code==422
    assert online.put(P+'/charms',headers=headers(),json={'revision':1,'minor':{'Gut':4}}).status_code==422
    assert online.put(P+'/charms',headers=headers('bob'),json={'revision':1}).status_code==404

def test_ranking_requires_tier_level_and_uses_only_supported_catalogue(online):
    assert online.get(P+'/bounties/ranking?level=100&tier=master',headers=headers()).status_code==422
    with next(app.dependency_overrides[get_session]())as s:
        s.add(Creature(name='Gladiator',difficulty='Easy',kills_required=500,charm_points=15));s.commit()
    result=online.get(P+'/bounties/ranking?level=100&tier=beginner',headers=headers())
    assert result.status_code==200,result.text
    row=next(r for r in result.json()['items']if r['name']=='Gladiator')
    assert row['score']>0 and any('Arena' in p['name']for p in row['spots'])
    assert all('kills_per_hour'not in r for r in result.json()['items'])

def test_technical_export_is_fresh_owned_and_has_accesses(online):
    assert online.get('/characters/1/technical-sheet',headers=headers('bob')).status_code==404
    online.patch('/characters/1',headers=headers(),json={'level':470,'gender':'male','skills':{'sword':110}})
    online.patch('/characters/1/bestiary/1',headers=headers(),json={'kills':2000,'echo_warden_completed':True,'animus_mastery':True})
    result=online.get('/characters/1/technical-sheet',headers=headers())
    assert result.status_code==200,result.text
    d=result.json();assert d['exported_at'] and d['character']['level']==470 and d['character']['skills']['sword']==110
    assert 'owner_id'not in d['character']
    assert d['bestiary']['summary']['valid_kills']==1000
    assert d['quests_and_access']['quests'] and 'spot_access' in d['quests_and_access']
    assert 'planning'in d and 'equipment'in d['character']

def stage_input(**kwargs):
    return {'character_id':1,'world':'Yubra','change':'hive','stage':3,'observed_at':datetime.now(timezone.utc).isoformat(),'share_author':True,**kwargs}

def test_stage_observation_preserves_board_latest_and_does_not_farm_badges(online):
    online.patch('/characters/1',headers=headers(),json={'world':'Yubra'})
    now=datetime.now(timezone.utc)
    with next(app.dependency_overrides[get_session]())as s:
        s.add(WorldBoardReport(world='Yubra',owner_id='bob-id',character_id=2,author_name='Bob Char',observed_at=now-timedelta(minutes=5),created_at=now-timedelta(minutes=5),game_date=period(now)[0],entries_json=json.dumps(['nomads']),fingerprint='native',reward_eligible=True));s.commit()
    response=online.post('/online/world-board/stages',headers=headers(),json=stage_input())
    assert response.status_code==200,response.text
    d=online.get('/online/world-board?world=Yubra',headers=headers()).json()
    assert d['latest']['author_name']=='Bob Char'
    assert d['stage_reports']['hive']['entries'][0]['stage']==3
    assert d['stage_reports']['hive']['current']is True
    assert d['contribution_progress']['days']==0
    assert online.post('/online/world-board/stages',headers=headers(),json=stage_input()).json()['duplicate']is True
    assert online.post('/online/world-board/stages',headers=headers(),json=stage_input(change='fiehonja',stage=2)).status_code==200
    assert online.post('/online/world-board/stages',headers=headers(),json=stage_input(world='Antica')).status_code==409
    assert online.post('/online/world-board/stages',headers=headers(),json=stage_input(share_author=False)).status_code==422
    assert online.post('/online/world-board/stages',headers=headers('bob'),json=stage_input()).status_code==404
    assert online.post('/online/world-board/stages',headers=headers(),json=stage_input(stage=4)).status_code==422
    assert online.post('/online/world-board/stages',headers=headers(),json=stage_input(observed_at='2026-01-01T10:00:00')).status_code==422

def test_deep_desert_coordinates_and_creatures():
    from app.services.hunt_spots import available_spots
    from app.services.world_map import map_point_for_spot
    spot=next(s for s in available_spots()if s.slug=='darashia-deep-desert')
    assert {c.name for c in spot.creatures}=={'Skeleton Elite Warrior','Undead Elite Gladiator','Furious Scorpion'}
    point=map_point_for_spot(spot.slug)
    assert (point['x'],point['y'],point['z'])==(33110,32386,7)

def test_many_stage_reports_cannot_hide_last_native_consultation(online):
    from app.services.world_board import board_payload
    now=datetime.now(timezone.utc)
    with next(app.dependency_overrides[get_session]())as s:
        rows=[WorldBoardReport(world='Yubra',owner_id='alice-id',author_name='Original',observed_at=now-timedelta(hours=2),game_date=period(now)[0],entries_json='["nomads"]',fingerprint='last-native')]
        for i in range(55):rows.append(WorldBoardReport(world='Yubra',owner_id=f'user-{i}',author_name='Stage',observed_at=now-timedelta(minutes=i),game_date=period(now)[0],entries_json='["stage-hive-3"]',fingerprint=f'stage-{i}'))
        s.add_all(rows);s.commit()
        d=board_payload(s,'Yubra',now)
        assert d['latest']['author_name']=='Original'
        assert len(d['history'])==50 and d['stage_reports']['hive']['current']

def test_every_charm_has_its_own_sprite_and_short_description():
    from app.services.planning import CHARMS
    rows=CHARMS['major']+CHARMS['minor']
    assert len(rows)==25
    assert all(c['description'] and len(c['description'])<130 for c in rows)
    assert len({c['image_url']for c in rows})==25
    assert all(c['image_url'].startswith('https://media.tibia.gg/client/images/ui/images/monster-bonus-effects/')for c in rows)
