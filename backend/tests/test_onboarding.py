from datetime import datetime,timezone
from sqlmodel import select
from app.main import app
from app.database import get_session
from app.models import(AccountOnboarding,Character,BestiaryProgress,BosstiaryProgress,HuntObjective,CharacterGoal,PawFurProgress)
from app.services.account_deletion import request_deletion
from test_online import online,headers
P='/online/onboarding'

def get(client,who='alice'):
    result=client.get(P,headers=headers(who));assert result.status_code==200,result.text
    assert result.headers['cache-control']=='private, no-store'
    return result.json()

def act(client,action,revision,who='alice',**extra):
    return client.patch(P,headers=headers(who),json={'action':action,'revision':revision,**extra})

def test_legacy_is_opt_in_and_preferences_are_private(online):
    assert online.get(P).status_code==401
    assert get(online)['mode']=='available'
    result=act(online,'start',0);assert result.status_code==200,result.text
    assert result.json()['mode']=='active'and result.json()['steps']==[{'id':'character','done':True},{'id':'progress','done':False},{'id':'goal','done':False}]
    assert get(online,'bob')['mode']=='available'
    assert 'owner_id'not in result.json()
    assert act(online,'dismiss',1,owner_id='bob-id').status_code==422
    assert act(online,'start',True).status_code==422


def test_new_first_character_activates_once_and_failed_save_does_not(online):
    assert online.delete('/characters/2',headers=headers('bob')).status_code==200
    result=online.post('/characters',headers=headers('bob'),json={'name':'First Bob','level':140})
    assert result.status_code==200,result.text
    assert get(online,'bob')['mode']=='active'
    assert act(online,'dismiss',0,'bob').status_code==200
    assert online.post('/characters',headers=headers('bob'),json={'name':'Second Bob'}).status_code==200
    assert get(online,'bob')['mode']=='dismissed'
    assert online.post('/characters',headers=headers(),json={'name':'Alice Char'}).status_code==409
    assert get(online)['mode']=='available'


def test_first_import_activates_and_saved_progress_is_recognized(online):
    assert online.delete('/characters/2',headers=headers('bob')).status_code==200
    payload={'schema_version':1,'source':'tibia-bestiary-tracker','exported_at':datetime.now(timezone.utc).isoformat(),'character':{'name':'Imported Bob'},'bestiary':{'items':[{'name':'Dragon','kills':20}]}}
    assert online.post('/online/imports/preview',headers=headers('bob'),json=payload).status_code==200
    assert get(online,'bob')['mode']=='available'  # A preview does not activate or finish steps.
    result=online.post('/online/imports/confirm',headers=headers('bob'),json=payload);assert result.status_code==200,result.text
    state=get(online,'bob');assert state['mode']=='active'and state['steps'][1]['done']and not state['steps'][2]['done']
    assert act(online,'complete',0,'bob').status_code==409


def test_foreign_progress_does_not_count_and_clicking_does_not_finish(online):
    act(online,'start',0)
    with next(app.dependency_overrides[get_session]())as session:
        session.add(BestiaryProgress(character_id=2,creature_id=1,kills=20));session.add(HuntObjective(character_id=2,creature_id=1));session.commit()
    assert not any(s['done']for s in get(online)['steps'][1:])
    assert act(online,'complete',1).status_code==409
    assert act(online,'start',1,steps={'progress':True}).status_code==422


def test_completion_is_verified_and_remains_hidden_after_data_removal(online):
    act(online,'start',0)
    with next(app.dependency_overrides[get_session]())as session:
        session.add(BestiaryProgress(character_id=1,creature_id=1,kills=1));session.add(HuntObjective(character_id=1,creature_id=1));session.commit()
    state=get(online);assert state['finished']and state['mode']=='active'
    response=act(online,'complete',state['revision']);assert response.status_code==200,response.text
    assert response.json()['mode']=='completed'and response.json()['completed_at']
    assert act(online,'complete',state['revision']).status_code==200
    with next(app.dependency_overrides[get_session]())as session:
        for model in [BestiaryProgress,HuntObjective]:
            for row in session.exec(select(model).where(model.character_id==1)):session.delete(row)
        session.commit()
    assert get(online)['mode']=='completed'and not get(online)['finished']


def test_revision_conflict_does_not_override_a_dismissal(online):
    act(online,'start',0)
    assert act(online,'dismiss',1).json()['revision']==2
    assert act(online,'start',1).status_code==409
    assert get(online)['mode']=='dismissed'
    assert act(online,'dismiss',1).status_code==200
    assert act(online,'start',2).json()['mode']=='active'


def test_manual_echo_boss_progress_and_account_goals_are_supported(online):
    with next(app.dependency_overrides[get_session]())as session:
        session.add(BestiaryProgress(character_id=1,creature_id=1,kills=0,echo_warden_completed=True));session.add(CharacterGoal(character_id=1,daily_valid_kills=100));session.commit()
    assert get(online)['finished']
    with next(app.dependency_overrides[get_session]())as session:
        for model in [BestiaryProgress,CharacterGoal]:
            for row in session.exec(select(model).where(model.character_id==1)):session.delete(row)
        session.add(BosstiaryProgress(character_id=1,boss_id=1,kills=1));session.add(PawFurProgress(character_id=1,task_slug='badger',active=True));session.commit()
    assert get(online)['finished']


def test_account_deletion_removes_only_its_guide(online):
    act(online,'start',0);act(online,'start',0,'bob')
    with next(app.dependency_overrides[get_session]())as session:
        request_deletion(session,'alice-id','alice@example.test')
        assert session.get(AccountOnboarding,'alice-id')is None
        assert session.get(AccountOnboarding,'bob-id')is not None
