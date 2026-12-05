import pytest
from app.services.creature_loot import normalize_loot
from test_online import online,headers


def test_reference_drops_use_tags_not_hunt_history():
    result=normalize_loot({'name':'Vampire','lastUpdated':'2026-12-01','lootStatistics':[
        {'itemName':'Gold Coin','chance':'0-60','rarity':'common'},
        {'itemName':'Vampire Teeth','rarity':'uncommon'},
        {'itemName':'vampire teeth'}, {'itemName':'{{Invalid}}'}, None]},'Vampire')
    assert len(result['items'])==2
    assert result['items'][0]['name']=='Vampire Teeth'
    assert any(t['key']=='imbuement' for t in result['items'][0]['tags'])
    assert 'chance' not in result['items'][1]  # The API's "chance" can be a quantity, not a percentage.
    assert result['reference_available'] is True and result['relevant_count']==1
    assert result['updated_at']=='2026-12-01'


def test_missing_reference_is_distinct_from_empty_or_unclassified():
    assert normalize_loot({'name':'Rat'},'Rat')['reference_available'] is False
    assert normalize_loot({'name':'Rat','lootStatistics':[]},'Rat')['reference_available'] is True
    assert normalize_loot({'name':'Rat','lootStatistics':[{'itemName':'Gold Coin'}]},'Rat')['relevant_count']==0
    with pytest.raises(ValueError):normalize_loot({'name':'Dragon'},'Rat')
    with pytest.raises(ValueError):normalize_loot({'name':'Rat','lootStatistics':{}},'Rat')


def test_drops_route_handles_unavailable_source_and_missing_creature(online,monkeypatch):
    from app.services import creature_loot
    monkeypatch.setattr(creature_loot,'get_creature_loot',lambda name:normalize_loot({'name':name,'lootStatistics':[{'itemName':'Green Dragon Leather'}]},name))
    result=online.get('/creatures/1/drops',headers=headers())
    assert result.status_code==200 and result.json()['relevant_count']==1
    assert online.get('/creatures/999/drops',headers=headers()).status_code==404
    def fail(name):raise OSError('reference unavailable')
    monkeypatch.setattr(creature_loot,'get_creature_loot',fail)
    assert online.get('/creatures/1/drops',headers=headers()).status_code==502


def test_boss_drops_are_resolved_by_boss_id_without_changing_progress(online,monkeypatch):
    from app.services import creature_loot
    seen=[]
    def reference(name):
        seen.append(name)
        return normalize_loot({'name':name,'lootStatistics':[{'itemName':'Vampire Teeth'}]},name)
    monkeypatch.setattr(creature_loot,'get_creature_loot',reference)
    assert online.get('/bosses/1/drops').status_code==401
    result=online.get('/bosses/1/drops',headers=headers())
    assert result.status_code==200 and result.json()['name']=='Scarlett Etzel'
    assert result.json()['relevant_count']==1
    assert seen==['Scarlett Etzel']
    assert online.get('/bosses/999/drops',headers=headers()).status_code==404
    assert online.get('/characters/1/bosstiary',headers=headers()).json()['items'][0]['kills']==0
    def fail(name):raise ValueError('malformed reference')
    monkeypatch.setattr(creature_loot,'get_creature_loot',fail)
    assert online.get('/bosses/1/drops',headers=headers()).status_code==502
