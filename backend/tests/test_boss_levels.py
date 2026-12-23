from test_online import online, headers
from app.services.boss_levels import boss_level_metadata, level_catalog
from app.services.boss_details import get_boss_details
from app.services.reference_language import numbers
from app.services.stored_boss_references import stored_reference


def test_levels_distinguish_required_access_and_recommended_preparation():
    boss=boss_level_metadata('The Fear Feaster')
    assert boss['required_level']==250 and boss['recommended_level']==350
    assert 'equipe' in boss['level_note'] and boss['level_source_url']
    assert boss_level_metadata('Grand Master Oberon')['required_level']==250
    assert boss_level_metadata('Scarlett Etzel')['recommended_level']==300
    assert boss_level_metadata('Drume')['required_level']==250
    unknown=boss_level_metadata('Unknown Boss')
    assert unknown['required_level'] is None and unknown['recommended_level'] is None
    # A quest-wide level recommendation is not a confirmed gate or boss recommendation.
    assert boss_level_metadata('Timira the Many-Headed')['required_level'] is None
    assert boss_level_metadata('Timira the Many-Headed')['recommended_level'] is None


def test_fear_feaster_saved_guide_is_complete_without_network(monkeypatch):
    monkeypatch.setattr('app.services.boss_details._cached_details',lambda *args: (_ for _ in ()).throw(AssertionError('Network access')))
    boss=get_boss_details('The Fear Feaster')
    assert boss['text_language']=='pt-BR' and boss['untranslated_fields']==[]
    assert all(text in boss['strategy']for text in ['Phobias','Horrors','Fears','Symbol of Fear','30 segundos','dano de morte'])
    assert 'blocker' in boss['strategy'] and boss['strategy_source_url'].startswith('https://')
    saved=stored_reference('The Fear Feaster')
    assert numbers(saved['reference']['strategy'])==numbers(saved['portuguese']['strategy'])
    assert 'Symbol of Fear' in boss['original_texts']['strategy']
    assert boss['hitpoints']==290000 # Overlay preserves combat metadata.
    assert boss['required_level']==250 and boss['recommended_level']==350


def test_boss_rows_and_details_have_consistent_levels_without_progress_changes(online):
    rows=online.get('/characters/1/bosstiary',headers=headers()).json()['items']
    detail=online.get('/bosses/1/details',headers=headers())
    assert detail.status_code==200,detail.text
    for field in ['required_level','recommended_level','level_source_url']:
        assert detail.json()[field]==rows[0][field]
    assert rows[0]['kills']==0


def test_level_profiles_are_sourced_and_never_set_missing_minimum_to_zero():
    for entry in level_catalog().values():
        assert entry['level_source_url'].startswith('https://') and entry['level_reviewed_at']
        assert entry['required_level'] is None or type(entry['required_level']) is int and entry['required_level']>0
        if entry['required_level'] is not None and entry['recommended_level'] is not None:
            assert entry['recommended_level']>=entry['required_level']
