import json
from test_online import online, headers
from test_achievements import get
from app.main import app
from app.database import get_session
from app.models import BestiaryProgress, Creature, QuestProgress
from app.services.achievements import build_achievements
from app.services.quest_catalog import BY_SLUG


def save(client, slug, status='completed', unlocked=None, char=1):
    r=client.put(f'/characters/{char}/quests/{slug}',headers=headers(),json={'status':status,'unlocked':unlocked or []})
    assert r.status_code==200,r.text
    return r.json()


def test_animus_unique_and_independent_of_kills(online):
    second=online.post('/characters',headers=headers(),json={'name':'Second Soul'}).json()['id']
    for char in (1,second):
        online.patch(f'/characters/{char}/bestiary/1',headers=headers(),json={'kills':0,'animus_mastery':True})
    data=get(online)
    assert data['metrics']['animus']==1 and data['metrics']['completed']==0
    badge=next(b for b in data['items'] if b['id']=='animus_1')
    assert badge['unlocked'] and not badge['secret']
    assert [b['target'] for b in data['items'] if b['family']=='animus']==[1,10,50,100,200]
    online.patch('/characters/1/bestiary/1',headers=headers(),json={'kills':0,'animus_mastery':False})
    assert get(online)['metrics']['animus']==1
    online.delete(f'/characters/{second}',headers=headers())
    assert get(online)['metrics']['animus']==0


def test_quests_and_accesses_deduplicate_and_partial_is_not_complete(online):
    second=online.post('/characters',headers=headers(),json={'name':'Second Explorer'}).json()['id']
    for char in (1,second):save(online,'travelling-trader','in_progress',['rashid'],char)
    data=get(online)
    assert data['metrics']['accesses']==1 and data['metrics']['quests']==0
    assert next(b for b in data['items'] if b['id']=='accesses_1')['unlocked']
    assert not next(b for b in data['items'] if b['id']=='quests_1')['unlocked']
    for char in (1,second):save(online,'travelling-trader',char=char)
    assert get(online)['metrics']['quests']==1
    save(online,'travelling-trader','unknown',char=1)
    assert get(online)['metrics']['quests']==1
    online.delete(f'/characters/{second}',headers=headers())
    data=get(online)
    assert data['metrics']['quests']==data['metrics']['accesses']==0


def test_secret_merchant_reveals_and_relocks(online):
    data=get(online)
    assert 'trading_passport' not in json.dumps(data) and 'Passaporte do mercador' not in json.dumps(data)
    for slug in ('travelling-trader','postman','djinn-green'):save(online,slug)
    badge=next(b for b in get(online)['items'] if b['id']=='secret_trading_passport')
    assert badge['secret'] and badge['unlocked']
    save(online,'postman','in_progress')
    assert not any(b['id']=='secret_trading_passport' for b in get(online)['items'])


def test_old_feyrist_does_not_award_completed_quest_or_dream_secret(online):
    for session in app.dependency_overrides[get_session]():
        session.add(QuestProgress(character_id=1,quest_slug='threatened-dreams',status='completed',unlocked_json='["feyrist"]'))
        session.add(QuestProgress(character_id=1,quest_slug='removed-quest',status='completed',unlocked_json='["obsolete"]'))
        session.commit()
    data=get(online)
    assert data['metrics']['quests']==0 and data['metrics']['accesses']==1
    assert not any(b['id']=='secret_dream_doors' for b in data['items'])
    checklist=save(online,'threatened-dreams')
    data=get(online)
    assert data['metrics']['quests']==1 and data['metrics']['accesses']==len(BY_SLUG['threatened-dreams']['milestones'])
    assert any(b['id']=='secret_dream_doors' for b in data['items'])


def test_public_account_badges_include_private_progress_only_when_opted_in(online):
    private=online.post('/characters',headers=headers(),json={'name':'Private Soul','guild_public':False}).json()['id']
    online.patch(f'/characters/{private}/bestiary/1',headers=headers(),json={'kills':0,'animus_mastery':True})
    save(online,'travelling-trader',char=private)
    assert get(online)['metrics']['animus']==get(online)['metrics']['quests']==1
    assert get(online,'bob')['metrics']['animus']==get(online,'bob')['metrics']['quests']==0
    online.patch('/online/characters/1/visibility',headers=headers(),json={'public':True})
    online.patch('/online/appearance',headers=headers(),json={'badges_public':True})
    public=online.get('/online/profiles/1',headers=headers('bob')).json()['badges']
    assert all(any(b['family']==family for b in public['items']) for family in ('animus','quests','accesses'))
    save(online,'travelling-trader')
    public=online.get('/online/profiles/1',headers=headers('bob')).json()['badges']
    assert any(b['id']=='quests_1' for b in public['items'])
    online.patch('/online/appearance',headers=headers(),json={'badges_public':False})
    assert online.get('/online/profiles/1',headers=headers('bob')).json()['badges']=={'shared':False}


def test_animus_secrets_and_hunt_projection_preserve_masteries(online):
    for session in app.dependency_overrides[get_session]():
        for i in range(10):
            session.add(Creature(id=100+i,name=f'Soul {i}',kills_required=5,charm_points=5,bestiary_class=f'Class {i}'))
            session.add(BestiaryProgress(character_id=1,creature_id=100+i,kills=5,echo_warden_completed=True,animus_mastery=True))
        session.commit()
        projected=build_achievements(session,'alice-id',projection={'character_id':1,'bestiary':{100:6},'bosstiary':{}})
        assert projected['metrics']['animus']==10
    data=get(online)
    ids={b['id'] for b in data['items']}
    assert {'animus_10','secret_souls_and_echoes','secret_soul_frontiers'}<=ids
    online.patch('/characters/1/bestiary/100',headers=headers(),json={'kills':4})
    assert 'secret_souls_and_echoes' not in {b['id'] for b in get(online)['items']}
