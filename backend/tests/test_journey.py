from test_online import online,headers
from app.main import app
from app.database import get_session
from app.models import HuntObjective,WeeklyHuntTarget,BossObjective,PawFurProgress,QuestProgress,Character,BestiaryProgress,CharacterPlanning


def seeded(online):
    with next(app.dependency_overrides[get_session]())as session:
        session.add_all([HuntObjective(character_id=1,creature_id=1),WeeklyHuntTarget(character_id=1,creature_id=1),BossObjective(character_id=1,boss_id=1),PawFurProgress(character_id=1,task_slug='badger',kills=300,active=True),QuestProgress(character_id=1,quest_slug='citizen-outfits',status='in_progress',unlocked_json='["backpack"]')])
        char=session.get(Character,1);char.cosmetics={'rewards':{'citizen':{'status':'wanted','addons':[]}}};session.add(char);session.commit()
    response=online.get('/characters/1/journey',headers=headers());assert response.status_code==200,response.text
    return response.json()


def test_existing_objectives_are_private_combined_and_do_not_infer_progress(online):
    data=seeded(online)
    dragon=[r for r in data['items']if r['title']=='Dragon'];assert len(dragon)==1
    assert dragon[0]['roles']==['creature','weekly']
    assert data['summary']['creature']==1 and data['summary']['weekly']==1
    assert {r['kind']for r in data['items']}=={'creature','boss','paw','quest','cosmetic'}
    task=next(r for r in data['items']if r['kind']=='paw');assert task['percent']==100 and task['action']['delivery_pending']
    assert len(data['next_actions'])==3 and data['revision']==0
    quests=online.get('/characters/1/quests',headers=headers()).json()['quests']
    assert next(q for q in quests if q['slug']=='citizen-outfits')['unlocked']==['backpack']
    assert online.get('/characters/1/journey',headers=headers('bob')).status_code==404
    assert online.get('/characters/1/journey').status_code==401
    with next(app.dependency_overrides[get_session]())as session:assert session.get(CharacterPlanning,(1,'journey'))is None


def test_primary_objective_is_persisted_per_character_with_conflict_check(online):
    data=seeded(online)
    r=online.put('/characters/1/journey/primary',headers=headers(),json={'primary':'cosmetic:citizen','revision':0})
    assert r.status_code==200 and r.json()['primary']['key']=='cosmetic:citizen'
    assert r.json()['next_actions'][0]['key']=='cosmetic:citizen'
    assert online.get('/characters/1/journey',headers=headers()).json()['revision']==1
    assert online.put('/characters/1/journey/primary',headers=headers(),json={'primary':None,'revision':0}).status_code==409
    assert online.put('/characters/1/journey/primary',headers=headers('bob'),json={'primary':None,'revision':1}).status_code==404
    assert online.put('/characters/1/journey/primary',headers=headers(),json={'primary':'quest:unknown','revision':1}).status_code==409
    assert online.put('/characters/1/journey/primary',headers=headers(),json={'primary':None,'revision':1}).json()['primary']is None


def test_completed_or_removed_primary_is_not_reassigned_or_deleted_by_read(online):
    seeded(online)
    online.put('/characters/1/journey/primary',headers=headers(),json={'primary':'creature:1','revision':0})
    with next(app.dependency_overrides[get_session]())as session:
        session.delete(session.get(HuntObjective,(1,1)));session.commit()
    assert online.get('/characters/1/journey',headers=headers()).json()['primary']['key']=='creature:1' # Weekly is still selected.
    with next(app.dependency_overrides[get_session]())as session:
        session.add(BestiaryProgress(character_id=1,creature_id=1,kills=1000));session.commit()
    data=online.get('/characters/1/journey',headers=headers()).json()
    assert data['primary']['action']['weekly_target']is True # Bestiary completion doesn't finish the weekly task.
    with next(app.dependency_overrides[get_session]())as session:
        session.delete(session.get(WeeklyHuntTarget,(1,1)));session.commit()
    data=online.get('/characters/1/journey',headers=headers()).json()
    assert data['primary']is None and data['primary_unavailable']is True and data['revision']==1
    assert data['saved_primary']=='creature:1'
    assert online.get('/characters/2/journey',headers=headers('bob')).json()['items']==[]


def test_equipment_purchase_plan_is_linked_without_changing_the_active_set(online):
    with next(app.dependency_overrides[get_session]())as session:
        char=session.get(Character,1)
        char.equipment={'active_id':'current','sets':[{'id':'current','name':'Em uso','slots':{}}],'upgrade_plans':[{'id':'next','name':'Próximo set','world':'Deslumbra'}]}
        session.add(char);session.commit()
    data=online.get('/characters/1/journey',headers=headers()).json()
    row=next(r for r in data['items']if r['kind']=='equipment')
    assert row['action']['plan_id']=='next' and row['title']=='Próximo set'
    with next(app.dependency_overrides[get_session]())as session:
        assert session.get(Character,1).equipment['active_id']=='current'
