import json
from app.database import get_session
from app.main import app
from app.models import QuestProgress
from app.services.quest_catalog import QUESTS,BY_SLUG,MILESTONES,SPOT_REQUIREMENTS
from app.services.quest_guide import BRIEFS,LOG_REFERENCES
from test_online import online,headers
from test_quest_access import item,put


def test_requested_regional_quests_are_unique_and_sourced(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    for slug in ('20-years-a-cook','lost-brother','uneasy-alliance','oramond'):
        assert sum(q['slug']==slug for q in QUESTS)==1
        q=item(data,slug)
        assert q['status']=='unknown' and q['unlocked']==[]
        assert q['reviewed_at']=='2026-12-28'
        assert q['guide']['reviewed_at']=='2026-12-28'
        assert q['source_url'].startswith('https://')
        assert set(q['dependencies'])<=set(MILESTONES)
        assert len(q['milestones'])<=30
        assert set(LOG_REFERENCES['quests'][slug]['milestones'])<={m['slug'] for m in q['milestones']}
        assert all(r['slug'] in BY_SLUG for r in BRIEFS['quests'][slug].get('related_quests',[]))
    assert item(data,'20-years-a-cook')['recommended_level']==400
    assert item(data,'uneasy-alliance')['dependencies']==['new-frontier:days-doom']
    assert item(data,'oramond')['required_level']==0
    assert item(data,'oramond')['dependencies']==[]
    assert online.get('/characters/1/quests',headers=headers('bob')).status_code==404


def test_cook_entrances_do_not_imply_machine_outfit_or_boss_victories(online):
    data=put(online,'20-years-a-cook',unlocked=['bulltaur-entry']).json()
    assert data['spot_access']['poh-bulltaur-lair']['status']=='unlocked'
    assert data['spot_access']['nimmersatt-breeding-ground']['status']=='pending'
    assert item(data,'20-years-a-cook')['unlocked']==['bulltaur-entry']
    assert data['boss_access']['despor']['status']=='pending'
    data=put(online,'20-years-a-cook',unlocked=['bulltaur-entry','breeding-ground']).json()
    assert data['spot_access']['nimmersatt-breeding-ground']['status']=='conditional'
    assert data['boss_access']['despor']['status']=='pending'
    data=put(online,'20-years-a-cook',unlocked=['dragon-hoard']).json()
    assert data['boss_access']['despor']['status']=='conditional'
    assert 'outfit' not in item(data,'20-years-a-cook')['unlocked']
    assert item(data,'new-frontier')['status']=='unknown'
    assert set(SPOT_REQUIREMENTS['poh-bulltaur-lair'])=={'20-years-a-cook:bulltaur-entry'}


def test_lost_brother_keeps_existing_completion_and_does_not_gate_regular_asuras(online):
    data=put(online,'lost-brother','completed').json()
    q=item(data,'lost-brother')
    assert q['unlocked']==['report'] and q['status']=='completed'
    assert q['quest_log']['name']=='Adventurers Guild'
    assert {'Dawnfire Asura','Midnight Asura','Frost Flower Asura','Hellspawn'}=={c['name'] for g in q['encounters']['groups'] for c in g['creatures']}
    assert not any('lost-brother:report' in keys for slug,keys in SPOT_REQUIREMENTS.items() if slug in ('asura-palace','asura-mirror'))
    assert item(data,'within-tides')['status']=='unknown'


def test_oramond_checklist_never_promotes_rathleton_or_counts_votes(online):
    data=put(online,'oramond','completed').json()
    q=item(data,'oramond')
    assert q['checklist_only'] is True
    assert len(q['unlocked'])==22
    assert item(data,'rathleton')['status']=='unknown'
    assert data['spot_access']['oramond-glooth-bandits']['status']=='unknown'
    assert 'oramond-west' not in data['spot_access']
    assert len(q['unlocked'])==len(q['milestones'])
    assert put(online,'oramond',unlocked=['citizen']).status_code==422


def test_old_frontier_milestones_survive_without_guessing_mission_six(online):
    old=['zao','muggy-plains','mage-tower']
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(QuestProgress(character_id=1,quest_slug='new-frontier',status='completed',unlocked_json=json.dumps(old)))
        session.commit()
    data=online.get('/characters/1/quests',headers=headers()).json()
    q=item(data,'new-frontier')
    assert q['status']=='in_progress' and set(q['unlocked'])==set(old)
    assert item(data,'uneasy-alliance')['dependency_steps'][0]['unlocked'] is False
    data=put(online,'new-frontier',unlocked=old+['days-doom']).json()
    assert item(data,'uneasy-alliance')['dependency_steps'][0]['unlocked'] is True
    assert item(data,'uneasy-alliance')['status']=='unknown'
