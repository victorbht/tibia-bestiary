import json
from datetime import datetime, timezone, timedelta
import pytest
from sqlmodel import select
from test_online import online, headers
from test_world_board import setup_world
from app.main import app
from app.database import get_session
from app.models import Character, Creature, BestiaryProgress, WeeklyHuntTarget, HuntObjective, WorldBoardReport
from app.services.world_board import CATALOG,period
from app.services.world_board_opportunities import LINKS,opportunities


def seed(client,event,names):
    setup_world(client)
    ids={}
    for session in app.dependency_overrides[get_session]():
        for i,name in enumerate(names,10):
            session.add(Creature(id=i,name=name,kills_required=100,charm_points=15));ids[name]=i
        now=datetime.now(timezone.utc)
        session.add(WorldBoardReport(world='Yubra',owner_id='bob-id',character_id=2,author_name='Bob',observed_at=now,
            game_date=period(now)[0],entries_json=json.dumps([event]),fingerprint='report',reward_eligible=True))
        session.commit()
    return ids


def get(client,cid=1,world='Yubra',who='alice'):
    return client.get(f'/online/world-board?world={world}&character_id={cid}',headers=headers(who))

@pytest.mark.parametrize('event,expected',[
 ('poacher-hauntings',{'Gloom Wolf','Ghost Wolf'}),
 ('poacher-wildlife',{'Bear','Boar','War Wolf','Wolf'}),
 ('poacher-hunters',{'Hunter','Poacher','Wolf'}),
])
def test_poacher_state_excludes_other_rotations(online,event,expected):
    names=['Gloom Wolf','Ghost Wolf','Bear','Boar','War Wolf','Wolf','Hunter','Poacher','Wyvern']
    seed(online,event,names);data=get(online).json()['opportunities']
    assert data['status']=='current' and data['mapped_changes']==1
    assert {c['name'] for spot in data['items'] for c in spot['creatures']}==expected
    assert data['summary']['unique_creatures']==len(expected)
    assert data['summary']['potential_base_charm']==15*len(expected)


def test_nomad_alternatives_never_multiply_totals_or_use_wrong_variant(online):
    ids=seed(online,'nomads',['Nomad (Blue)','Nomad','Nomad (Female)'])
    for session in app.dependency_overrides[get_session]():
        session.add(BestiaryProgress(character_id=1,creature_id=ids['Nomad (Blue)'],kills=90));session.add(HuntObjective(character_id=1,creature_id=ids['Nomad (Blue)']));session.commit()
    data=get(online).json()['opportunities']
    assert len(data['items'])==3 and data['summary']['unique_creatures']==1
    assert data['summary']['remaining_valid_kills']==10 and data['summary']['potential_base_charm']==15
    assert all(spot['creatures'][0]['name']=='Nomad (Blue)' and spot['creatures'][0]['is_objective'] for spot in data['items'])
    assert all('alternativos' in spot['availability_note'] for spot in data['items'])


def test_completed_species_only_stay_for_weekly_and_add_no_charm(online):
    ids=seed(online,'poacher-hauntings',['Gloom Wolf','Ghost Wolf'])
    for session in app.dependency_overrides[get_session]():
        for cid in ids.values():session.add(BestiaryProgress(character_id=1,creature_id=cid,kills=150,echo_warden_completed=True))
        session.add(WeeklyHuntTarget(character_id=1,creature_id=ids['Gloom Wolf']));session.commit()
    data=get(online).json()['opportunities']
    assert data['summary']=={'unique_creatures':0,'weekly_creatures':1,'remaining_valid_kills':0,'potential_base_charm':0,'spots':1}
    row=data['items'][0]['creatures'][0]
    assert row['completed'] and row['is_weekly_target'] and row['progress_percent']==100
    for session in app.dependency_overrides[get_session]():assert session.exec(select(BestiaryProgress.kills).where(BestiaryProgress.character_id==1)).all()==[150,150]


def test_private_character_scope_and_other_worlds(online):
    ids=seed(online,'poacher-hauntings',['Gloom Wolf','Ghost Wolf'])
    for session in app.dependency_overrides[get_session]():
        for cid in ids.values():session.add(BestiaryProgress(character_id=2,creature_id=cid,kills=100))
        session.commit()
    assert get(online).json()['opportunities']['summary']['unique_creatures']==2
    assert get(online,cid=2).status_code==404
    assert get(online,cid=2,who='bob').json()['opportunities']['summary']['unique_creatures']==0
    for session in app.dependency_overrides[get_session]():
        char=session.get(Character,1);char.world='Antica';session.add(char);session.commit()
    result=get(online).json()['opportunities']
    assert result['status']=='different_world' and result['items']==[]


def test_expired_or_withdrawn_reports_never_generate_current_suggestions(online):
    seed(online,'nomads',['Nomad (Blue)'])
    for session in app.dependency_overrides[get_session]():
        row=session.exec(select(WorldBoardReport)).first();row.game_date='2000-01-01';session.add(row);session.commit()
    assert get(online).json()['opportunities']['status']=='expired'
    assert get(online).json()['opportunities']['items']==[]
    for session in app.dependency_overrides[get_session]():
        row=session.exec(select(WorldBoardReport)).first();row.withdrawn=True;session.add(row);session.commit()
    assert get(online).json()['opportunities']['status']=='no_report'


def test_unsupported_changes_and_missing_catalog_are_explicit(online):
    seed(online,'oriental-trader',['Gloom Wolf'])
    result=get(online).json()['opportunities']
    assert result['items']==[] and result['mapped_changes']==0
    assert result['unmapped_changes'][0]['id']=='oriental-trader'
    for session in app.dependency_overrides[get_session]():
        row=session.exec(select(WorldBoardReport)).first();row.entries_json='["nomads"]';session.add(row);session.commit()
    result=get(online).json()['opportunities']
    assert result['items']==[] and 'Nomad (Blue)' in result['missing_creatures']


def test_fury_gate_keeps_level_warning_and_omits_rare_dragonling(online):
    seed(online,'fury-gates',['Dragon Lord','Dragonling'])
    for session in app.dependency_overrides[get_session]():
        char=session.get(Character,1);char.level=50;session.add(char);session.commit()
    result=get(online).json()['opportunities'];spot=result['items'][0]
    assert spot['above_level'] and [c['name'] for c in spot['creatures']]==['Dragon Lord']
    assert 'cidade' in spot['availability_note'] and 'rara' in spot['availability_note']


def test_seasonal_change_outside_april_is_not_suggested(online):
    seed(online,'chyllfroest',['Stampor'])
    for session in app.dependency_overrides[get_session]():
        now=datetime(2026,12,6,12,tzinfo=timezone.utc)
        latest={'id':1,'world':'Yubra','current':True,'expires_at':(now+timedelta(hours=1)).isoformat(),'entries':[CATALOG['chyllfroest']]}
        result=opportunities(session,session.get(Character,1),latest,now)
        assert result['items']==[] and result['unmapped_changes'][0]['id']=='chyllfroest'


def test_links_only_reference_existing_non_generic_spots():
    from app.services.hunt_spots import available_spots
    spots={s.slug:s for s in available_spots()}
    for event,rule in LINKS.items():
        assert event in CATALOG
        for slug in rule['spots']:
            assert slug in spots
            assert set(rule.get('creatures',())) <= {c.name for c in spots[slug].creatures}
