from sqlmodel import select
from app.database import get_session
from app.main import app
from app.models import ReferenceTranslation
from app.services import boss_details,boss_translation,stored_boss_references
from app.services.translation_cache import save_translations
from app.services.reference_language import translation_key
from test_online import online,headers


def test_public_reference_renders_without_a_translation_request(online,monkeypatch):
    details={'name':'Scarlett Etzel','location':'Cobra Bastion','strategy':'Attack once.','notes':None,'spawn_type':'Triggered','resistances':{}}
    monkeypatch.setattr(stored_boss_references,'stored_reference',lambda name:None)
    monkeypatch.setattr(boss_details,'_cached_details',lambda *args:(details,('Scarlett Etzel','Cobra Bastion')))
    monkeypatch.setattr(boss_translation,'translate_reference',lambda *args:(_ for _ in ()).throw(AssertionError('Unexpected translation')))
    result=online.get('/bosses/1/reference',headers=headers())
    assert result.status_code==200 and result.json()['strategy']=='Attack once.'
    assert online.get('/bosses/999/reference',headers=headers()).status_code==404


def test_existing_saved_translations_reused_without_provider_and_missing_source_not_translated(online,monkeypatch):
    details={'name':'Scarlett Etzel','location':None,'strategy':'Attack once.','notes':None,'spawn_type':'Triggered','resistances':{}}
    monkeypatch.setattr(stored_boss_references,'stored_reference',lambda name:None)
    monkeypatch.setattr(boss_details,'_cached_details',lambda *args:(details,()))
    monkeypatch.setattr(boss_translation,'translate_reference',lambda *args:(_ for _ in ()).throw(AssertionError('Translation must not run')))
    with next(app.dependency_overrides[get_session]())as session:
        save_translations(session,{'strategy':'Ataque uma vez.','original_texts':details,'translated_fields':['strategy']},())
    first=online.get('/bosses/1/details',headers=headers()).json()
    assert first['strategy']=='Ataque uma vez.' and first['description_mode']=='stored'
    details['strategy']='Attack twice.'
    next_=online.get('/bosses/1/details',headers=headers()).json()
    assert next_['strategy']=='Attack twice.' and next_['untranslated_fields']==['strategy']
    with next(app.dependency_overrides[get_session]())as session:
        keys={row.source_hash for row in session.exec(select(ReferenceTranslation)).all()}
    assert translation_key('Attack twice.',()) not in keys


def test_published_portuguese_snapshot_works_with_reference_and_translator_offline(online,monkeypatch):
    entry={'reference':{'name':'Scarlett Etzel','strategy':'Attack once.','location':'Cobra Bastion','notes':None,'spawn_type':'Triggered','resistances':{}},'terms':(),
           'portuguese':{'strategy':'Ataque uma vez.','location':'Cobra Bastion'},'prepared_at':'2026-12-13T00:00:00Z'}
    monkeypatch.setattr(stored_boss_references,'stored_reference',lambda name:entry)
    def forbidden(*args,**kwargs):raise AssertionError('No external reference or translation call')
    monkeypatch.setattr(boss_details,'_cached_details',forbidden)
    monkeypatch.setattr(boss_translation,'translate_reference',forbidden)
    result=online.get('/bosses/1/details',headers=headers())
    assert result.status_code==200,result.text
    assert result.json()['strategy']=='Ataque uma vez.' and result.json()['text_language']=='pt-BR'
    assert online.get('/bosses/1/reference',headers=headers()).json()['strategy']=='Attack once.'
    assert stored_boss_references.localize_stored({'reference':{'strategy':'Attack 5 times.'},'portuguese':{'strategy':'Ataque 6 vezes.'}})['untranslated_fields']==['strategy']


def test_published_catalog_has_portuguese_for_all_available_fields_and_keeps_numbers():
    from app.services.reference_language import TEXT_FIELDS,numbers
    entries=stored_boss_references.catalog()
    assert len(entries)>=316
    for key,entry in entries.items():
        assert key==entry['reference']['name'].casefold()
        assert entry['reference']['source_url'].startswith('https://')
        result=stored_boss_references.localize_stored(entry)
        assert not result['untranslated_fields'],key
        for field in TEXT_FIELDS:
            source=entry['reference'].get(field)
            if source:
                assert result[field] and numbers(result[field])==numbers(source),(key,field)


def test_published_catalog_does_not_import_the_runtime_translator():
    import subprocess,sys
    command="import sys;sys.modules['app.services.boss_translation']=None;from app.services.boss_details import get_boss_details;assert get_boss_details('Scarlett Etzel')['text_language']=='pt-BR'"
    subprocess.run([sys.executable,'-c',command],check=True,capture_output=True,text=True)


def test_gallery_markup_is_not_a_boss_description():
    text='Notes.\n<gallery>\nMorgaroth.jpg|Damage 2007\n</gallery>\nEnd.\nArthom.png'
    assert boss_details.plain_wiki(text)=='Notes.\n\nEnd.'
