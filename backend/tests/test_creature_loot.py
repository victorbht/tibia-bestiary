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


def test_rare_flags_and_highlights_do_not_depend_on_tags_prices_or_quantity():
    result=normalize_loot({'name':'Scarlett Etzel','lootStatistics':[
        {'itemName':'Cobra Sword','rarity':' VERY-RARE '},
        {'itemName':'Vampire Teeth','rarity':'rare'},
        {'itemName':'Ring of Healing','rarity':'semi-rare'},
        {'itemName':'Gold Coin','chance':'0.01%','rarity':'common'},
        {'itemName':'Unknown Item','chance':0.001,'rarity':'rare?'},
        {'itemName':'No Classification','rarity':True}]},'Scarlett Etzel')
    rows={r['name']:r for r in result['items']}
    assert rows['Cobra Sword']['is_rare']and rows['Cobra Sword']['rarity_key']=='very rare'
    assert rows['Vampire Teeth']['is_rare']and rows['Vampire Teeth']['tags']
    assert not rows['Ring of Healing']['is_rare'] and not rows['Gold Coin']['is_rare']
    assert rows['Unknown Item']['rarity_key']is None and not rows['Unknown Item']['is_rare']
    assert not rows['No Classification']['is_rare']
    assert result['rare_count']==2
    assert result['highlight_count']==len([r for r in result['items']if r['tags']or r['is_rare']])
    assert result['highlight_count']<result['relevant_count']+result['rare_count']
    assert all('chance'not in r for r in result['items'])


def test_duplicate_drop_merges_missing_rarity_but_conflicts_are_not_claimed_rare():
    result=normalize_loot({'name':'Rat','lootStatistics':[
        {'itemName':'Cobra Hood'}, {'itemName':'cobra hood','rarity':'very rare'},
        {'itemName':'Cobra Sword','rarity':'rare'}, {'itemName':'cobra sword','rarity':'common'},
        {'itemName':'Cobra Sword','rarity':'very rare'}]},'Rat')
    assert len(result['items'])==2 and result['rare_count']==1
    rows={r['name']:r for r in result['items']}
    assert rows['Cobra Hood']['is_rare']
    assert rows['Cobra Sword']['rarity_conflict']and not rows['Cobra Sword']['is_rare']


def test_boss_route_exposes_rare_count_and_keeps_untagged_rares(online,monkeypatch):
    from app.services import creature_loot
    monkeypatch.setattr(creature_loot,'get_creature_loot',lambda name:normalize_loot({'name':name,'lootStatistics':[{'itemName':'Cobra Sword','rarity':'very rare'}]},name))
    result=online.get('/bosses/1/drops',headers=headers())
    assert result.status_code==200,result.text
    data=result.json();assert data['rare_count']==1 and data['highlight_count']==1
    assert data['relevant_count']==0 and data['items'][0]['tags']==[]
    assert online.get('/characters/1/bosstiary',headers=headers()).json()['items'][0]['kills']==0


def test_published_boss_references_fill_missing_source_rarity_without_network(monkeypatch):
    from app.services import creature_loot
    def fail(*args,**kwargs):raise AssertionError('Published boss drops should not need an external request')
    monkeypatch.setattr(creature_loot,'urlopen',fail)
    expected={'Alptramun':'Dream Shroud','Arachir the Ancient One':'Bloody Edge','Grand Master Oberon':'Falcon Plate','Drume':'Lion Plate','Timira The Many-Headed':'Naga Sword'}
    for name,item in expected.items():
        result=creature_loot.get_creature_loot(name)
        assert result['source']=='TibiaWiki BR' and result['source_url'].startswith('https://www.tibiawiki.com.br/wiki/')
        assert result['source_revision'] and result['checked_at']
        assert result['rare_count']>0
        found=next(row for row in result['items']if row['name']==item)
        assert found['is_rare'] and found['rarity_key']in ('rare','very rare')


def test_unclassified_drops_are_counted_as_unknown_not_confirmed_absent():
    result=normalize_loot({'name':'Boss','lootStatistics':[{'itemName':'Unknown Item'},{'itemName':'Gold Coin','rarity':'common'}]},'Boss')
    assert result['rare_count']==0 and result['classified_count']==1 and result['unclassified_count']==1


def test_semirare_and_always_are_preserved_without_inventing_drop_chances():
    from app.services.creature_loot import stored_boss_loot
    oberon=stored_boss_loot('Grand Master Oberon')
    sword=next(row for row in oberon['items']if row['name']=='Falcon Longsword')
    assert sword['rarity_key']=='semi-rare' and not sword['is_rare']
    ferumbras=stored_boss_loot('Ferumbras')
    hat=next(row for row in ferumbras['items']if row['name']=="Ferumbras' Hat")
    assert hat['rarity_key']=='always' and not hat['is_rare']
    assert all('chance'not in row for row in ferumbras['items'])
