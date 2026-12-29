from copy import deepcopy
from urllib.parse import urlparse
import pytest
from app.services.boss_combat_guides import guides,combat_guide,useful_strategy
from app.services.boss_details import get_boss_details
from app.services.stored_boss_references import catalog,localize_stored


@pytest.mark.parametrize('value',[None,'','Unknown','Desconhecido.','Nenhum.','See Primal Ordeal Quest.','Consulte 25 Years of Tibia Quest.'])
def test_placeholders_never_imply_no_mechanic(value):
    reference={'strategy':value}
    guide=combat_guide('Unreviewed Test Boss',reference)
    assert guide['mechanics_status']=='unverified' and guide['coverage']=='missing'
    assert guide['reference_strategy'] is None and guide['reviewed_at'] is None
    assert guide['steps']==[]


def test_all_published_entries_have_explicit_coverage_and_reviewed_guides_have_provenance():
    assert len(catalog())>=320
    assert len(guides())>=149
    assert set(guides())<=set(catalog())
    for key,entry in catalog().items():
        guide=combat_guide(key,localize_stored(entry))
        assert guide['coverage'] in ('reviewed','reference_only','missing')
        assert guide['mechanics_status'] in ('mechanics','direct','unverified')
        if guide['coverage']=='reviewed':
            assert guide['name'].casefold()==key
            assert guide['steps'] and all(step['title'] and step['description']for step in guide['steps'])
            assert guide['reviewed_at'] and guide['sources']
            assert all(urlparse(s['url']).scheme=='https' and urlparse(s['url']).hostname for s in guide['sources'])
        else:
            assert guide['mechanics_status']=='unverified'
            assert guide['reviewed_at'] is None


def test_timiras_final_direct_fight_does_not_hide_earlier_water_mechanics(monkeypatch):
    monkeypatch.setattr('app.services.boss_details._cached_details',lambda *a:pytest.fail('Reviewed snapshots must work offline'))
    data=get_boss_details('Timira The Many-Headed');guide=data['combat_guide']
    assert guide['mechanics_status']=='mechanics' and len(guide['steps'])==3
    text=str(guide)
    assert all(word in text for word in ('Sparkles','Shattered Water','Corrupted Trapped Water','30 segundos','combate direto'))
    # Public reference data and its original text are retained separately.
    assert data['original_texts']['strategy']==catalog()['timira the many-headed']['reference']['strategy']


def test_reviewed_direct_combat_is_explicit_and_never_used_for_unknown_sources():
    guide=get_boss_details('Custodian')['combat_guide']
    assert guide['mechanics_status']=='direct' and guide['coverage']=='reviewed'
    assert 'Earth' in str(guide)
    assert combat_guide('Unknown Test Boss',{'strategy':None})['mechanics_status']=='unverified'
    assert combat_guide('Unknown Test Boss',{'strategy':'Simple combat instructions.'})['coverage']=='reference_only'
    assert combat_guide('Unknown Test Boss',{'strategy':'English instructions.','untranslated_fields':['strategy']})['coverage']=='missing'


def test_key_phase_guides_include_failure_conditions_and_priorities():
    expected={
        'Drume':['Usurper Commanders','Energy','trocas de alvo'],
        'Scarlett Etzel':['espelhos','único jogador','Galthen'],
        'Anomaly':['Charged Anomaly','vórtices vermelhos'],
        'Magma Bubble':['Charged Flame','Unchained Fires','crystallomancer'],
        'The Pale Worm':['Hunger Worm','A Weak Spot','rampa'],
        'Ferumbras Mortal Shell':['Rift Invaders','Soul Splinters','Rift Fragments','mergulho'],
        'Arbaziloth':['Fishing Rod','Forgemaster','Overcharged Demons'],
    }
    for name,terms in expected.items():
        guide=get_boss_details(name)['combat_guide']
        assert guide['coverage']=='reviewed'
        assert all(term in str(guide)for term in terms),name
    assert get_boss_details('Ghulosh')['combat_guide']['mechanics_status']=='mechanics'
    for name in ('Ghulosh','Gorzindel','Mazzinor'):
        assert any('Fire' in warning and 'cura' in warning for warning in get_boss_details(name)['combat_guide']['warnings'])
    assert get_boss_details("Goshnar's Megalomania")['combat_guide']['scope']=='key_mechanics'


def test_reference_only_and_new_bosses_are_not_silently_classified_as_direct(monkeypatch):
    reference={'name':'New Test Boss','strategy':None,'location':None,'notes':None,'spawn_type':None,'source_url':'https://example.invalid/boss'}
    monkeypatch.setattr('app.services.boss_details._cached_details',lambda *a:(deepcopy(reference),()))
    value=get_boss_details('New Test Boss')
    assert value['combat_guide']['coverage']=='missing'
    assert value['combat_guide']['mechanics_status']=='unverified'
    assert value['strategy'] is None


def test_a_caller_cannot_mutate_other_players_combat_guides():
    before=deepcopy(guides()['drume'])
    value=combat_guide('Drume',{})
    value['steps'][0]['description']='changed'
    assert guides()['drume']==before


def test_new_event_and_phase_guides_preserve_critical_failure_conditions():
    expected={
        'The Percht Queen':['20 Branches','quatro Warm Fires','Burning Man','Ice cura','25 minutos'],
        'The Mega Magmaoid':['quatro Magmaoids','dois Massive Magmaoids','5.000','Death','10 minutos'],
        'Raging Mage':['2.000','250','Energized','zera','cinco minutos'],
        'Vladrukh':['Blood Pools','quatro Vampiric Essences','Vampire Bats','refletem','Poison Gas','15 minutos'],
    }
    for name,terms in expected.items():
        guide=get_boss_details(name)['combat_guide']
        assert guide['coverage']=='reviewed' and guide['mechanics_status']=='mechanics'
        assert all(term in str(guide)for term in terms),name


def test_asura_palace_and_true_asuri_do_not_share_the_wrong_requirements():
    required={
        'The Diamond Blossom':'Doublet',
        'The Blazing Rose':'Silver Chimes',
        'The Lily Of Night':'Perfume Flacon',
    }
    for name,item in required.items():
        guide=get_boss_details(name)['combat_guide']
        assert guide['mechanics_status']=='mechanics'
        assert item in str(guide) and 'invulnerável' in str(guide)
    for name in ('The Moonlight Aster','The Flaming Orchid','The Winter Bloom'):
        guide=get_boss_details(name)['combat_guide']
        assert guide['mechanics_status']=='direct'
        assert '20 horas' in str(guide)
        assert not any(item in str(guide) for item in required.values())
