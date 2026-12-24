import pytest
from sqlalchemy import text
from sqlmodel import Session, create_engine
from sqlmodel.pool import StaticPool
from test_online import online,headers
from app.models import Character


def test_optional_profile_and_partial_skill_updates(online):
    legacy=online.get('/characters/1',headers=headers()).json()
    assert legacy['gender'] is None and legacy['skills']=={}
    result=online.patch('/characters/1',headers=headers(),json={'gender':'male','skills':{'sword':112,'axe':95,'magic_level':0}})
    assert result.status_code==200
    assert result.json()['gender']=='male' and result.json()['skills']=={'sword':112,'axe':95,'magic_level':0}
    result=online.patch('/characters/1',headers=headers(),json={'skills':{'sword':113,'axe':None}}).json()
    assert result['skills']=={'sword':113,'magic_level':0} and result['gender']=='male'
    assert online.patch('/characters/1',headers=headers(),json={'level':151}).json()['skills']==result['skills']
    cleared=online.patch('/characters/1',headers=headers(),json={'gender':None,'skills':None}).json()
    assert cleared['skills']=={} and cleared['gender'] is None

@pytest.mark.parametrize('payload',[
 {'gender':'unknown'},{'gender':True},{'skills':{'sword':-1}},{'skills':{'sword':1.5}},
 {'skills':{'sword':'110'}},{'skills':{'sword':True}},{'skills':{'magic_level':1001}},{'skills':{'equipment':50}},
])
def test_invalid_profile_values_rejected(online,payload):
    assert online.patch('/characters/1',headers=headers(),json=payload).status_code==422


def test_profile_creation_and_ownership(online):
    result=online.post('/characters',headers=headers(),json={'name':'Profile Character','gender':'female','skills':{'distance':110,'shielding':80}})
    assert result.status_code==200 and result.json()['skills']=={'distance':110,'shielding':80}
    cid=result.json()['id']
    assert online.patch(f'/characters/{cid}',headers=headers('bob'),json={'gender':'male','skills':{'distance':1}}).status_code==404
    assert online.get(f'/characters/{cid}',headers=headers()).json()['gender']=='female'
    # A public profile doesn't implicitly publish the new skill values.
    public=online.get(f'/online/profiles/{cid}',headers=headers('bob')).json()
    assert 'skills' not in public['character']


def test_legacy_sqlite_migration_preserves_character_and_unknown_values(monkeypatch):
    from app import database
    engine=create_engine('sqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    with engine.begin() as c:
        c.execute(text('CREATE TABLE character (id INTEGER PRIMARY KEY, name VARCHAR NOT NULL, world VARCHAR, vocation VARCHAR)'))
        c.execute(text("INSERT INTO character (id,name,world,vocation) VALUES (1,'Legacy','Yubra','Knight')"))
    monkeypatch.setattr(database,'engine',engine);monkeypatch.setattr(database,'IS_POSTGRES',False)
    database.init_db();database.init_db()
    with Session(engine) as s:
        char=s.get(Character,1)
        assert char.name=='Legacy' and char.gender is None and char.skills=={} and char.equipment=={}
        assert char.cosmetics=={} and char.cosmetics_public is False


def test_snapshot_import_preserves_profile_and_accepts_older_files(online):
    from datetime import datetime,timezone,timedelta
    base={'schema_version':1,'source':'tibia-bestiary-tracker','exported_at':(datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat(),
          'character':{'name':'Imported Female','gender':'female','skills':{'magic_level':99}},'bestiary':{'items':[]}}
    preview=online.post('/online/imports/preview',headers=headers(),json=base)
    assert preview.status_code==200 and preview.json()['character']['gender']=='female'
    assert preview.json()['character']['skills']['magic_level']==99
    confirm=online.post('/online/imports/confirm',headers=headers(),json={**base,'fingerprint':preview.json()['fingerprint'],'guild_public':False})
    assert confirm.status_code==200,confirm.text
    assert confirm.json()['character']['skills']['magic_level']==99 and confirm.json()['character']['gender']=='female'
    old={**base,'character':{'name':'Imported Legacy'}}
    preview=online.post('/online/imports/preview',headers=headers(),json=old)
    assert preview.status_code==200 and preview.json()['character']['gender'] is None
