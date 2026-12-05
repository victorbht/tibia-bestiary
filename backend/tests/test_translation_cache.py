from sqlmodel import select
from app.database import get_session
from app.main import app
from app.models import ReferenceTranslation
from app.services import boss_details,boss_translation
from test_online import online,headers


def test_public_reference_renders_without_a_translation_request(online,monkeypatch):
    details={'name':'Scarlett Etzel','location':'Cobra Bastion','strategy':'Attack once.','notes':None,'spawn_type':'Triggered','resistances':{}}
    monkeypatch.setattr(boss_details,'_cached_details',lambda *args:(details,('Scarlett Etzel','Cobra Bastion')))
    monkeypatch.setattr(boss_translation,'translate_reference',lambda *args:(_ for _ in ()).throw(AssertionError('Unexpected translation')))
    result=online.get('/bosses/1/reference',headers=headers())
    assert result.status_code==200 and result.json()['strategy']=='Attack once.'
    assert online.get('/bosses/999/reference',headers=headers()).status_code==404


def test_valid_translations_survive_memory_cache_reset_and_source_changes_invalidate_them(online,monkeypatch):
    details={'name':'Scarlett Etzel','location':None,'strategy':'Attack once.','notes':None,'spawn_type':'Triggered','resistances':{}}
    monkeypatch.setattr(boss_details,'_cached_details',lambda *args:(details,()))
    calls=[]
    def translate(text,terms=()):calls.append(text);return 'Ataque uma vez.'
    monkeypatch.setattr(boss_translation,'translate_reference',translate)
    first=online.get('/bosses/1/details',headers=headers()).json()
    assert first['strategy']=='Ataque uma vez.' and calls==['Attack once.']
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.exec(select(ReferenceTranslation)).all()
    def offline(*args):raise TimeoutError()
    monkeypatch.setattr(boss_translation,'translate_reference',offline)
    second=online.get('/bosses/1/details',headers=headers()).json()
    assert second['strategy']=='Ataque uma vez.' and second['untranslated_fields']==[]
    details['strategy']='Attack twice.'
    third=online.get('/bosses/1/details',headers=headers()).json()
    assert third['strategy']=='Attack twice.' and third['untranslated_fields']==['strategy']
    with next(app.dependency_overrides[get_session]()) as session:
        keys={row.source_hash for row in session.exec(select(ReferenceTranslation)).all()}
    assert boss_translation.translation_key('Attack twice.',()) not in keys
