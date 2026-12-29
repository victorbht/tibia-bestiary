import json
from sqlmodel import select
from app.database import get_session
from app.main import app
from app.models import QuestProgress
from app.services.quest_catalog import BY_SLUG, MILESTONES, SPOT_REQUIREMENTS, BOSS_REQUIREMENTS
from app.services.quest_guide import BRIEFS, LOG_REFERENCES
from test_online import online, headers
from test_quest_access import put, item


def test_reviewed_boss_routes_have_start_preparation_and_log_for_every_checkpoint(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    for slug in ('order-falcon','order-cobra','order-lion','within-tides'):
        q=item(data,slug)
        assert q['status']=='unknown' and q['unlocked']==[]
        assert len(q['guide']['route'])==4
        assert q['guide']['start']['npc'] and q['guide']['prepare']
        assert q['guide']['reviewed_at']=='2026-12-29'
        assert all(m['quest_log'] for m in q['milestones'])
        assert all(r['slug'] in BY_SLUG for r in q['guide']['related_quests'])
    assert item(data,'order-falcon')['quest_log']['name']=='The Secret Library'
    assert item(data,'order-cobra')['quest_log']['name']=='Grave Danger'
    assert '300 abates combinados' in str(item(data,'within-tides')['guide']['route'])


def test_regional_entrance_does_not_grant_internal_barriers_or_bosses(online):
    data=put(online,'order-falcon',unlocked=['bastion']).json()
    assert data['spot_access']['falcon-bastion']['status']=='conditional'
    assert data['boss_access']['grand master oberon']['status']=='pending'
    assert SPOT_REQUIREMENTS['falcon-bastion']==['order-falcon:bastion']
    data=put(online,'order-cobra',unlocked=['bastion']).json()
    assert data['spot_access']['cobra-bastion']['status']=='conditional'
    assert data['boss_access']['scarlett etzel']['status']=='pending'
    data=put(online,'order-lion',unlocked=['bounac']).json()
    assert data['spot_access']['bounac-agrestic-chickens']['status']=='unlocked'
    assert data['spot_access']['bounac-usurper-camp']['status']=='conditional'
    assert not item(data,'order-lion')['unlocked']==['castle']
    assert data['boss_access']['drume']['status'] not in ('unlocked','conditional')
    assert data['spot_access']['bounacean-lion-crypt-warriors']['status'] not in ('unlocked','conditional')


def test_legacy_boss_access_remains_valid_without_inventing_new_entrance_progress(online):
    old={'order-falcon':['oberon','investigation'],'order-cobra':['scarlett','investigation'],'order-lion':['castle','drume']}
    with next(app.dependency_overrides[get_session]()) as session:
        for slug,stages in old.items():
            session.add(QuestProgress(character_id=1,quest_slug=slug,status='completed',unlocked_json=json.dumps(stages)))
        session.commit()
    data=online.get('/characters/1/quests',headers=headers()).json()
    for slug,stages in old.items():
        assert item(data,slug)['status']=='in_progress'
        assert set(item(data,slug)['unlocked'])==set(stages)
    for boss in ('grand master oberon','scarlett etzel','drume'):
        assert data['boss_access'][boss]['status']=='unlocked'
    with next(app.dependency_overrides[get_session]()) as session:
        for row in session.exec(select(QuestProgress).where(QuestProgress.character_id==1)).all():
            assert row.status=='completed'
            assert json.loads(row.unlocked_json)==old[row.quest_slug]


def test_gnomprona_travel_is_not_magma_or_hazard_access(online):
    data=put(online,'primal-ordeal',unlocked=['expedition']).json()
    for spot in ('gnomprona-sparkling-pools','gnomprona-crystal-enigma','gnomprona-monster-graveyard'):
        assert data['spot_access'][spot]['status']=='conditional'
    assert data['boss_access']['magma bubble']['status'] not in ('unlocked','conditional')
    assert data['boss_access']['the primal menace']['status'] not in ('unlocked','conditional')
    data=put(online,'primal-ordeal','completed').json()
    assert data['boss_access']['magma bubble']['status'] not in ('unlocked','conditional')
    data=put(online,'within-tides','completed').json()
    assert data['boss_access']['magma bubble']['status']=='unlocked'
    assert data['boss_access']['the primal menace']['status']=='conditional'
    assert item(data,'lost-brother')['status']=='unknown'


def test_crypt_requires_its_own_kesar_route_not_just_bounac_or_drume(online):
    put(online,'order-lion',unlocked=['drume'])
    data=put(online,'galthen-lost-queen',unlocked=['crypt']).json()
    assert data['spot_access']['bounacean-lion-crypt-warriors']['status']=='unlocked'
    assert data['spot_access']['forest-of-life-carnisylvans']['status']=='pending'
    assert data['boss_access']['megasylvan yselda']['status']=='pending'


def test_new_quests_and_event_access_have_valid_explicit_references(online):
    for slug in ('primal-ordeal','first-dragon'):
        q=BY_SLUG[slug]
        assert set(q['dependencies'])<=set(MILESTONES)
        assert all(k in MILESTONES for keys in BOSS_REQUIREMENTS.values() for k in keys)
        assert set(LOG_REFERENCES['quests'][slug]['milestones'])=={m['slug'] for m in q['milestones']}
        assert BRIEFS['quests'][slug]['source_url'].startswith('https://')
    data=put(online,'first-dragon',unlocked=['tamoril','power']).json()
    assert data['boss_access']['tazhadur']['status']=='conditional'
    assert '14 de janeiro' in data['boss_access']['tazhadur']['conditions'][0]
    assert data['boss_access']['the first dragon']['status'] not in ('unlocked','conditional')
    assert item(data,'first-dragon')['status']=='in_progress'
