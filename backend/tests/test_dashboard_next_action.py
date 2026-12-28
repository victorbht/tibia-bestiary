import json
import pytest
from dataclasses import replace
from sqlalchemy import event
from sqlmodel import select
from test_online import online, headers
from app.database import get_session
from app.main import app
from app.models import BestiaryProgress, Character, Creature, QuestProgress
from app.services import dashboard_next_action as service
from app.services.hunt_planner import HuntSpot, SpotCreature

BASE='/characters/1/hunt-planner/next-action'


def spot(name='Dragon', **changes):
    return replace(HuntSpot(slug='reviewed',name='Reviewed Cave',location='Test',recommended_level='50+',
        access_notes='',tags=('bestiary',),confidence='alta',source='https://example.invalid/verified',
        creatures=(SpotCreature(name,'alta'),)), **changes)


@pytest.fixture
def setup(online,monkeypatch):
    monkeypatch.setattr(service,'SPOT_REQUIREMENTS',{})
    monkeypatch.setattr(service,'SPOT_CONDITIONS',{})
    monkeypatch.setattr(service,'HUNT_SPOTS',(spot(),))
    with next(app.dependency_overrides[get_session]()) as session:
        char=session.get(Character,1);char.level=100;char.vocation='Elite Knight';session.add(char)
        session.add(BestiaryProgress(character_id=1,creature_id=1,kills=990));session.commit()
    return online


def test_target_exact_remaining_and_base_charm_is_read_only_and_private(setup):
    response=setup.get(BASE,headers=headers());assert response.status_code==200,response.text
    data=response.json()
    assert data['target']['name']=='Dragon' and data['target']['remaining_kills']==10
    assert data['target']['charm_points']==25 and data['reason']=='started'
    assert data['spot']['slug']=='reviewed' and data['spot']['access_status']=='unmapped'
    assert setup.get(BASE).status_code==401
    assert setup.get(BASE,headers=headers('bob')).status_code==404
    assert setup.get('/characters/999/hunt-planner/next-action',headers=headers()).status_code==404
    with next(app.dependency_overrides[get_session]()) as session:
        queries=[];engine=session.get_bind()
        def record(conn,cursor,statement,*args):queries.append(statement)
        event.listen(engine,'before_cursor_execute',record)
        try:service.dashboard_next_action(session,Character(id=1,level=100))
        finally:event.remove(engine,'before_cursor_execute',record)
        assert len(queries)==3 and all(q.lstrip().upper().startswith('SELECT') for q in queries)
        assert session.exec(select(BestiaryProgress)).one().kills==990


def test_started_targets_rank_by_remaining_and_completion_refreshes(setup,monkeypatch):
    monkeypatch.setattr(service,'HUNT_SPOTS',(spot(creatures=(SpotCreature('Dragon','alta'),SpotCreature('Rat','alta'),SpotCreature('Toad','alta'))),))
    with next(app.dependency_overrides[get_session]()) as session:
        session.add_all([Creature(id=2,name='Rat',kills_required=25,charm_points=1),Creature(id=3,name='Toad',kills_required=1,charm_points=1)])
        session.add(BestiaryProgress(character_id=1,creature_id=2,kills=20));session.commit()
    assert setup.get(BASE,headers=headers()).json()['target']['name']=='Rat'
    with next(app.dependency_overrides[get_session]()) as session:
        row=session.exec(select(BestiaryProgress).where(BestiaryProgress.creature_id==2)).one();row.kills=25;session.add(row);session.commit()
    assert setup.get(BASE,headers=headers()).json()['target']['name']=='Dragon'
    with next(app.dependency_overrides[get_session]()) as session:
        row=session.exec(select(BestiaryProgress).where(BestiaryProgress.creature_id==1)).one();row.kills=1001;session.add(row);session.commit()
    data=setup.get(BASE,headers=headers()).json();assert data['target']['name']=='Toad' and data['reason']=='new'


@pytest.mark.parametrize('changes',[
    {'recommended_level':'200+'},{'recommended_level':'sem referência'}, {'source':'Base curada beta'},
    {'confidence':'baixa'},{'tags':('evento sazonal',)},{'tags':('world change',)},
    {'tags':('mage',)},{'tags':('duo',)},{'recommended_level':'50+ (equipe)'}])
def test_unreliable_unavailable_or_profile_incompatible_spots_are_skipped(setup,monkeypatch,changes):
    monkeypatch.setattr(service,'HUNT_SPOTS',(spot(**changes),))
    data=setup.get(BASE,headers=headers()).json();assert data['target']is None and data['reason']=='no_match'


def test_missing_level_and_conditional_availability_do_not_claim_a_safe_hunt(setup,monkeypatch):
    monkeypatch.setattr(service,'SPOT_CONDITIONS',{'reviewed':['Requires current world change']})
    assert setup.get(BASE,headers=headers()).json()['target']is None
    with next(app.dependency_overrides[get_session]()) as session:
        char=session.get(Character,1);char.level=0;session.add(char);session.commit()
    assert setup.get(BASE,headers=headers()).json()['reason']=='profile_missing'


def test_access_requires_saved_character_milestones_including_expanded_quests(setup,monkeypatch):
    definition={'milestones':[{'slug':'cave'},{'slug':'new-step'}],'completion_uses_saved_milestones':True}
    monkeypatch.setattr(service,'BY_SLUG',{'test-quest':definition})
    monkeypatch.setattr(service,'SPOT_REQUIREMENTS',{'reviewed':('test-quest:new-step',)})
    assert setup.get(BASE,headers=headers()).json()['target']is None
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(QuestProgress(character_id=2,quest_slug='test-quest',status='completed',unlocked_json='["cave","new-step"]'))
        session.add(QuestProgress(character_id=1,quest_slug='test-quest',status='completed',unlocked_json='["cave"]'));session.commit()
    assert setup.get(BASE,headers=headers()).json()['target']is None
    with next(app.dependency_overrides[get_session]()) as session:
        row=session.get(QuestProgress,(1,'test-quest'));row.unlocked_json=json.dumps(['cave','new-step']);session.add(row);session.commit()
    assert setup.get(BASE,headers=headers()).json()['spot']['access_status']=='unlocked'


def test_event_creature_not_suggested_even_if_a_spot_lacks_event_tags(setup,monkeypatch):
    monkeypatch.setattr(service,'HUNT_SPOTS',(spot('Midnight Spawn'),))
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(Creature(id=2,name='Midnight Spawn',kills_required=5,charm_points=50));session.commit()
    assert setup.get(BASE,headers=headers()).json()['target']is None
