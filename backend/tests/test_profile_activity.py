import json
from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import ProgressChange, BestiaryProgress, BosstiaryProgress
from app.services.event_creatures import creature_events


def seed(changes, **kwargs):
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(ProgressChange(character_id=1, kind='hunt', title='PRIVATE HUNT', changes_json=json.dumps(changes), **kwargs))
        session.commit()


def test_activity_privacy_and_milestones(online):
    online.patch('/online/characters/1/visibility', headers=headers(), json={'public': True})
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(BestiaryProgress(character_id=1, creature_id=1, kills=1000, echo_warden_completed=True))
        session.commit()
    seed([{'kind':'bestiary', 'key':1, 'name':'PRIVATE NAME', 'before':{'kills':999}, 'after':{'kills':1000,'echo_warden_completed':True}}, {'kind':'hunt','key':1,'before':None,'after':{'raw_text':'SECRET'}}])
    url='/online/profiles/1'
    assert online.get(url, headers=headers('bob')).json()['activities'] is None
    own = online.get(url, headers=headers()).json()['activities']
    assert {a['kind'] for a in own} == {'bestiary','echo'}
    assert all(a['name']=='Dragon' and len(a['date'])==10 for a in own)
    assert 'PRIVATE' not in json.dumps(own) and 'SECRET' not in json.dumps(own)
    assert online.patch('/online/characters/1/visibility', headers=headers('bob'), json={'activity_public':True}).status_code==404
    assert online.patch('/online/characters/1/visibility', headers=headers(), json={'activity_public':True}).status_code==200
    assert online.get(url, headers=headers('bob')).json()['activities']==own
    online.patch('/online/characters/1/visibility', headers=headers(), json={'public':False})
    assert online.get(url, headers=headers('bob')).status_code==404


def test_no_fabrication_corrections_undo_or_duplicates(online):
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(BestiaryProgress(character_id=1, creature_id=1, kills=100, animus_mastery=True))
        session.add(BosstiaryProgress(character_id=1, boss_id=1, kills=20))
        session.commit()
    url='/online/profiles/1'
    assert online.get(url, headers=headers()).json()['activities']==[]
    seed([{'kind':'bestiary','key':1,'before':{'kills':0},'after':{'kills':1000}}])
    seed([{'kind':'bestiary','key':1,'before':{},'after':{'animus_mastery':True}}], undo_of=1)
    for _ in range(2):
        seed([{'kind':'bosstiary','key':1,'before':{'kills':4},'after':{'kills':20}}])
    activities=online.get(url, headers=headers()).json()['activities']
    assert len(activities)==1 and activities[0]['kind']=='bosstiary' and activities[0]['stage']==2


def test_reviewed_event_targets_only():
    assert creature_events('Midnight Spawn')==['The Lightbearer']
    assert creature_events('duskbringer')==['The Lightbearer']
    assert creature_events('Dragon')==[]
    assert creature_events('Undead Jester')==['April Month of Pranks']
    assert creature_events('Grynch Clan Goblin')==['Christmas']
