from test_online import online, headers
from app.services.boss_appearance import appearance_metadata, access_catalog


def test_appearance_uses_local_references_without_external_calls(monkeypatch):
    monkeypatch.setattr('app.services.boss_details.urlopen', lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('Network access')))
    assert 'raid' in appearance_metadata('Ferumbras')['appearance_types']
    oberon = appearance_metadata('Grand Master Oberon')
    assert {'triggered','lever','portal'} <= set(oberon['appearance_types'])
    assert oberon['appearance_sources']
    assert {'lever','portal'} <= set(appearance_metadata('Timira the Many-Headed')['appearance_types'])
    assert 'lever' in appearance_metadata('Drume')['appearance_types']
    assert 'portal' in appearance_metadata('Scarlett Etzel')['appearance_types']
    assert 'event' in appearance_metadata('The Percht Queen')['appearance_types']
    assert 'quest' in appearance_metadata('Ratasha')['appearance_types']


def test_missing_or_ambiguous_reference_is_not_inferred_from_category(monkeypatch):
    monkeypatch.setattr('app.services.boss_appearance.stored_reference', lambda _: {'reference': {'spawn_type': 'Unknown mechanism', 'notes':'Return through the portal after the battle'}})
    assert appearance_metadata('Unknown Boss')['appearance_types']==[]
    monkeypatch.setattr('app.services.boss_appearance.stored_reference', lambda _: {'reference': {'spawn_type': 'Event / triggered, Unique, Unblockable'}})
    assert appearance_metadata('Unknown Boss')['appearance_types']==['event','triggered','unique','unblockable']


def test_bosstiary_and_public_profile_expose_same_metadata(online):
    own = online.get('/characters/1/bosstiary', headers=headers()).json()['items']
    assert own[0]['name']=='Scarlett Etzel' and 'portal' in own[0]['appearance_types']
    public = online.get('/online/profiles/1', headers=headers()).json()['bosstiary']
    assert public[0]['appearance_types']==own[0]['appearance_types']
    assert own[0]['kills']==0


def test_reviewed_access_records_have_sources():
    for entry in access_catalog().values():
        assert entry['source_url'].startswith('https://') and entry['types']
