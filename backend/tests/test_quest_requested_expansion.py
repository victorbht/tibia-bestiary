import json
from test_online import online,headers
from app.models import QuestProgress
from app.main import app
from app.database import get_session
from app.services.quest_catalog import QUESTS,BY_SLUG,MILESTONES,SPOT_REQUIREMENTS
from app.services.hunt_planner import HUNT_SPOTS

NEW=('shadows-yalahar','fathers-burden','between-lines','bloody-tusks','feaster-souls','rotten-blood','shards-broken-moon','gravedigger-drefia','thieves-guild')

def test_requested_quests_are_unique_sourced_and_have_real_relations(online):
    assert len({q['slug']for q in QUESTS})==len(QUESTS)
    assert sum(q['slug']=='within-tides'for q in QUESTS)==1
    assert sum(q['slug']=='grave-danger'for q in QUESTS)==1
    data=online.get('/characters/1/quests',headers=headers()).json()
    spots={s.slug for s in HUNT_SPOTS}
    for slug in NEW:
        quest=next(q for q in data['quests']if q['slug']==slug)
        assert quest['status']=='unknown' and quest['unlocked']==[]
        assert len(quest['milestones'])>=2
        assert len({m['slug']for m in quest['milestones']})==len(quest['milestones'])
        assert quest['source_url'].startswith('https://') and quest['reviewed_at']=='2026-12-24'
        assert set(quest['dependencies'])<=set(MILESTONES)
        assert all(set(m['spots'])<=spots for m in quest['milestones'])
    assert BY_SLUG['fathers-burden']['required_level']==25
    assert BY_SLUG['gravedigger-drefia']['recommended_level']==60
    assert BY_SLUG['rotten-blood']['required_level']==250
    assert BY_SLUG['rotten-blood']['recommended_level']==800
    assert BY_SLUG['bloody-tusks']['recommended_level']==600
    assert BY_SLUG['between-lines']['required_level']==200
    assert BY_SLUG['between-lines']['recommended_level']is None
    assert not any(key.startswith('thieves-guild:')for key in BY_SLUG['shadows-yalahar']['dependencies'])
    assert 'Black Bert' in BY_SLUG['shadows-yalahar']['notes']


def test_existing_tides_progress_is_preserved_without_inventing_new_missions(online):
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(QuestProgress(character_id=1,quest_slug='within-tides',status='completed',unlocked_json=json.dumps(['marapur','timira'])))
        session.commit()
    data=online.get('/characters/1/quests',headers=headers()).json()
    quest=next(q for q in data['quests']if q['slug']=='within-tides')
    assert quest['unlocked']==['marapur','timira'] and quest['status']=='in_progress'
    assert {m['slug']for m in quest['milestones']}=={'marapur','timira','observatory','lovers','eggs','story-complete'}
    assert data['boss_access']['timira the many-headed']['status']=='unlocked'
    assert data['spot_access']['marapur-asura-citadel']['status']!='unlocked'
    with next(app.dependency_overrides[get_session]()) as session:
        row=session.get(QuestProgress,(1,'within-tides'))
        assert row.status=='completed' and json.loads(row.unlocked_json)==['marapur','timira']
    response=online.put('/characters/1/quests/within-tides',headers=headers(),json={'status':'completed','unlocked':[]})
    assert response.status_code==200
    assert len(next(q for q in response.json()['quests']if q['slug']=='within-tides')['unlocked'])==6


def test_rotten_blood_distinguishes_hunt_access_from_cycle_qualification(online):
    path='/characters/1/quests/rotten-blood'
    response=online.put(path,headers=headers(),json={'status':'in_progress','unlocked':['vestibule']})
    assert response.status_code==200,response.text
    data=response.json()
    assert all(r['unlocked']for r in data['spot_access']['rotten-blood-darklight-core']['requirements'])
    assert data['spot_access']['rotten-blood-darklight-core']['status']in ('unlocked','conditional')
    assert data['boss_access']['bakragore']['status']!='unlocked'
    data=online.put(path,headers=headers(),json={'status':'completed','unlocked':[]}).json()
    assert data['boss_access']['bakragore']['status']=='conditional'
    assert data['boss_access']['murcion']['status']=='conditional'
    assert data['boss_access']['bakragore']['conditions']
    assert online.put(path,headers=headers('bob'),json={'status':'completed','unlocked':[]}).status_code==404
    assert online.put(path,headers=headers(),json={'status':'in_progress','unlocked':['wrong-step']}).status_code==422


def test_expansion_keeps_cosmetics_and_encounters_explicit(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    by={q['slug']:q for q in data['quests']}
    for slug in ('fathers-burden','between-lines','bloody-tusks','rotten-blood','shards-broken-moon','within-tides'):
        assert 'cosmetics' in by[slug]['categories'] and by[slug]['cosmetic_rewards']
    assert 'Old Cape' in str(by['fathers-burden']['cosmetic_rewards'])
    for slug in ('between-lines','bloody-tusks','feaster-souls','rotten-blood','shards-broken-moon','gravedigger-drefia','grave-danger'):
        assert by[slug]['encounters']['groups'] and by[slug]['encounters']['source_url'].startswith('https://')
    assert next(m for m in by['within-tides']['milestones']if m['slug']=='lovers')['quest_log']['missions']==['Star-Crossed Lovers']
    assert set(SPOT_REQUIREMENTS['telas-modified-gnarlhounds'])=={'shadows-yalahar:laboratory'}
