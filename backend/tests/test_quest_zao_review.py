import json
from sqlmodel import select
from app.database import get_session
from app.main import app
from app.models import QuestProgress
from app.services.quest_catalog import BY_SLUG,MILESTONES,SPOT_REQUIREMENTS,BOSS_REQUIREMENTS
from test_online import online,headers
from test_quest_access import item,put


def test_children_has_preparation_and_five_individually_identifiable_missions(online):
    q=item(online.get('/characters/1/quests',headers=headers()).json(),'children-revolution')
    assert len(q['milestones'])==6 and q['unlocked']==[]
    assert [m['title'].split(' · ')[0]for m in q['milestones']]==['Preparação',*[f'Missão {i}'for i in range(1,6)]]
    assert all(m['quest_log'] and m['requirement'] for m in q['milestones'])
    assert q['guide']['start']['npc']=='Zalamon'
    text=str(q['milestones'])
    for term in ('Tactical Map','Chaochai','Flask of Poison','Extra Greasy Oil','quatro jogadores','dez minutos'):assert term in text
    data=put(online,'children-revolution',unlocked=['corruption','weapons']).json()
    assert item(data,'children-revolution')['status']=='in_progress'
    assert 'phantom-army' not in item(data,'children-revolution')['unlocked']
    assert not next(d for d in item(data,'wrath-emperor')['dependency_steps']if d['key']=='children-revolution:phantom-army')['unlocked']


def test_wrath_lists_twelve_missions_without_reinterpreting_old_access_flags(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    q=item(data,'wrath-emperor')
    missions=[m for m in q['milestones']if m['title'].startswith('Missão ')]
    assert [m['title'].split(' · ')[0]for m in missions]==[f'Missão {i}'for i in range(1,13)]
    assert len(q['milestones'])==15 and all(m['quest_log']for m in q['milestones'])
    text=str(q['milestones'])
    for term in ('Sacred Coal','Jade Basin','The Tail of the Keeper','Snake Sceptre','quatro Lizard Magistratus','seis Lizard Nobles','4/4','Izsh'):
        assert term in text
    data=put(online,'wrath-emperor',unlocked=['zzupplies','deep-banuta','razachai']).json()
    assert set(item(data,'wrath-emperor')['unlocked'])=={'zzupplies','deep-banuta','razachai'}
    assert 'sceptre' not in item(data,'wrath-emperor')['unlocked']
    assert 'payback' not in item(data,'wrath-emperor')['unlocked']
    assert item(data,'wrath-emperor')['status']=='in_progress'
    assert item(data,'wrath-emperor')['guide']['milestone_levels']['palace']==80


def test_rathleton_includes_cumulative_150_and_500_vote_promotions(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    q=item(data,'rathleton')
    assert [m['slug']for m in q['milestones']]==['commoner','inhabitant','citizen','squire']
    assert [m['title']for m in q['milestones']]==['Commoner · 50 votos','Inhabitant · 150 votos','Citizen · 300 votos','Squire · 500 votos']
    assert 'Hero of Rathleton' in q['milestones'][-1]['requirement']
    data=put(online,'rathleton',unlocked=['commoner','citizen']).json()
    assert 'squire' not in item(data,'rathleton')['unlocked']
    assert data['spot_access']['oramond-glooth-bandits']['status']=='unlocked'
    assert 'rathleton:squire' not in BOSS_REQUIREMENTS.get('professor maxxen',[])
    assert 'oramond-west' not in SPOT_REQUIREMENTS
    assert item(data,'oramond')['status']=='unknown'


def test_reading_legacy_completions_preserves_saved_confirmations_without_database_writes(online):
    old={'children-revolution':['phantom-army'],'wrath-emperor':['zzupplies','deep-banuta','razachai'],'rathleton':['commoner','citizen']}
    with next(app.dependency_overrides[get_session]()) as session:
        for slug,stages in old.items():session.add(QuestProgress(character_id=1,quest_slug=slug,status='completed',unlocked_json=json.dumps(stages)))
        session.commit()
    data=online.get('/characters/1/quests',headers=headers()).json()
    for slug,stages in old.items():
        assert item(data,slug)['status']=='in_progress'
        assert set(item(data,slug)['unlocked'])==set(stages)
    assert 'squire' not in item(data,'rathleton')['unlocked']
    assert data['spot_access']['zao-lizard-city']['status']=='unlocked'
    assert next(d for d in item(data,'wrath-emperor')['dependency_steps']if d['key']=='children-revolution:phantom-army')['unlocked']
    with next(app.dependency_overrides[get_session]()) as session:
        for row in session.exec(select(QuestProgress).where(QuestProgress.character_id==1)).all():
            assert row.status=='completed' and json.loads(row.unlocked_json)==old[row.quest_slug]


def test_new_completion_is_explicit_and_does_not_grant_other_quest_progress(online):
    for slug in ('children-revolution','wrath-emperor','rathleton'):
        data=put(online,slug,'completed').json()
        q=item(data,slug)
        assert q['status']=='completed' and len(q['unlocked'])==len(q['milestones'])
    assert item(data,'oramond')['status']=='unknown'
    assert online.get('/characters/1/quests',headers=headers('bob')).status_code==404
    for slug in ('children-revolution','wrath-emperor','rathleton'):
        assert set(BY_SLUG[slug]['dependencies'])<=set(MILESTONES)
