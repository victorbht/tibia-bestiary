import json
from test_online import online,headers
from app.services.item_catalog import EQUIPMENT,quest_links
from app.services.equipment_options import equipment_options
from app.models import Character,ItemReference
from sqlmodel import Session,select


def test_catalog_is_shared_paginated_and_references_are_explicit(online):
    assert online.get('/items').status_code==401
    result=online.get('/items?kind=equipment&limit=10',headers=headers())
    assert result.status_code==200
    assert result.json()['total']==len(EQUIPMENT) and len(result.json()['items'])==10
    assert online.get('/items?limit=101',headers=headers()).status_code==422
    assert online.get('/items?q=ornate%20chestplate',headers=headers('bob')).json()['items'][0]['equipment']['level']==200
    detail=online.get('/items/details?name=Ornate%20Chestplate',headers=headers()).json()
    assert detail['dropped_by']==['Jaul'] and detail['source_url'].startswith('https://tibia.fandom.com/wiki/')
    assert quest_links('Butterfly Ring')[0]['slug']=='threatened-dreams'
    assert quest_links('Invented item')==[]
    assert any(q['slug']=='grimvale'and q['relation']=='mentioned_in_reference'for q in quest_links('Foxtail Amulet'))


def test_profile_restrictions_and_temporary_items_are_enforced():
    knight=equipment_options(Character(name='K',level=150,vocation='Elite Knight'))
    assert not knight['missing_profile']
    assert all(i['level']<=150 and (not i['vocations'] or 'knight'in i['vocations'])and not i['temporary']for i in knight['items'])
    assert not any(i['name']=='Ornate Chestplate'for i in knight['items'])
    high=equipment_options(Character(name='K',level=200,vocation='Elite Knight'))
    assert any(i['name']=='Ornate Chestplate'for i in high['items'])
    assert not any(i['name']=='Gnome Helmet'for i in high['items'])
    assert equipment_options(Character(name='Unknown',level=200))['missing_profile']
    assert equipment_options(Character(name='Unknown',vocation='Knight'))['items']==[]


def test_price_edits_are_owned_and_keep_world_and_timestamps(online):
    online.patch('/characters/1',headers=headers(),json={'world':'Yubra'})
    result=online.put('/characters/1/equipment-prices',headers=headers(),json={'prices':[{'name':'Zaoan Helmet','unit_price':0}]})
    assert result.status_code==200,result.text
    p=result.json()['equipment']['prices'][0];assert p['world']=='Yubra'and p['unit_price']==0 and p['updated_at']
    assert online.put('/characters/1/equipment-prices',headers=headers('bob'),json={'prices':[]}).status_code==404
    online.patch('/characters/1',headers=headers(),json={'world':'Antica'})
    online.put('/characters/1/equipment-prices',headers=headers(),json={'prices':[{'name':'Zaoan Helmet','unit_price':100}]})
    prices=online.get('/characters/1/equipment-options',headers=headers()).json()['prices'];assert len(prices)==1 and prices[0]['world']=='Antica'
    assert online.put('/characters/1/equipment-prices',headers=headers(),json={'prices':[{'name':'fake','unit_price':100}]}).status_code==422
    online.put('/characters/1/equipment-prices',headers=headers(),json={'prices':[{'name':'Zaoan Helmet','unit_price':None}]})
    assert len(online.get('/characters/1/equipment-options',headers=headers()).json()['prices'])==0


def test_external_item_details_are_cached_shared_and_never_take_drops_from_player_hunts(online,monkeypatch):
    from app.services import item_catalog
    calls=[]
    monkeypatch.setitem(item_catalog.REFERENCES,'green dragon leather',{'name':'Green Dragon Leather'})
    class Response:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self):return json.dumps({'name':'Green Dragon Leather','droppedBy':['Dragon'],'additionalAttributes':{'entries':[]}}).encode()
    monkeypatch.setattr(item_catalog,'urlopen',lambda *a,**k:(calls.append(1)or Response()))
    path='/items/details?name=Green%20Dragon%20Leather'
    first=online.get(path,headers=headers()).json();second=online.get(path,headers=headers('bob')).json()
    assert first==second and first['dropped_by']==['Dragon']and len(calls)==1
    assert any(t['key']=='imbuement'for t in first['tags'])
    assert online.get('/items?q=green%20dragon%20leather',headers=headers()).json()['items']

def test_equipment_combined_filters_and_missing_values(online):
    h=headers()
    rows=online.get('/items?kind=equipment&slot=head&vocation=knight&level_max=230&imbue_min=1&protection=physical',headers=h).json()['items']
    assert rows and all(r['equipment']['slot']=='head' and r['equipment']['level']<=230 and r['equipment']['protections'].get('physical',0)>0 for r in rows)
    assert any(r['name']=='Terra Helmet' for r in rows)
    rows=online.get('/items?category=Sword%20Weapons&element=ice&classification=4&imbue_min=3&attack_min=1',headers=h).json()['items']
    assert any(r['name']=='Soulshredder' for r in rows)
    assert all(r['equipment']['elemental_attack'].get('ice',0)>0 and r['equipment']['classification']==4 for r in rows)
    rows=online.get('/items?attribute=magic%20level',headers=h).json()['items']
    assert rows and all('magic level' in r['equipment']['bonuses'].lower()for r in rows)
    assert online.get('/items?level_min=200&level_max=100',headers=h).status_code==422
    assert online.get('/items?imbue_min=-1',headers=h).status_code==422
    assert online.get('/items?classification=99',headers=h).status_code==422
    assert online.get('/items?element=bogus',headers=h).status_code==422

def test_expanded_equipment_covers_every_vocation_and_caster_elements(online):
    assert len(EQUIPMENT)>=1300
    for vocation in ('knight','paladin','sorcerer','druid','monk'):
        specific=[i for i in EQUIPMENT.values()if vocation in i['vocations']]
        assert any(i['slot']=='weapon'for i in specific)
        assert len({i['slot']for i in specific})>=5
        result=online.get(f'/items?kind=equipment&vocation={vocation}&slot=weapon&limit=100',headers=headers()).json()
        assert result['total']>0 and all(not r['equipment']['vocations']or vocation in r['equipment']['vocations']for r in result['items'])
    ice_rods=online.get('/items?category=Rods&element=ice',headers=headers()).json()['items']
    assert any(i['name']=='Lion Rod' and i['equipment']['damage_type']=='ice' for i in ice_rods)
    monk=EQUIPMENT['soulkamas']
    assert monk['vocations']==['monk'] and monk['hands']==2

def test_shared_index_expands_search_without_inventing_equipment(online):
    from app.services.item_catalog import REFERENCES
    assert len(REFERENCES)>=6500
    for kind,name in [('products','Green Dragon Leather'),('consumables','Strong Mana Potion'),('containers','Backpack'),('valuables','Small Diamond'),('tools','Shovel'),('tokens','Gold Token')]:
        result=online.get('/items',params={'q':name,'kind':kind},headers=headers()).json()
        row=next(r for r in result['items']if r['name']==name)
        assert row['equipment']is None
        assert row['category'] and row['image_url'].startswith('https://tibiadata.bytewizards.de/api/v1/assets/')
    response=online.get('/items?kind=equipment',headers=headers()).json()
    assert response['total']==len(EQUIPMENT)
    assert response['reference_count']>=6500

def test_snapshot_details_are_available_without_external_request(online,monkeypatch):
    from app.services import item_catalog
    from datetime import datetime,timezone
    # Test the fresh-snapshot path independently of the bundled file's age.
    reference=item_catalog.REFERENCES['green dragon leather']
    monkeypatch.setitem(item_catalog.REFERENCES,'green dragon leather',{
        **reference,'details':{**reference['details'],'checked_at':datetime.now(timezone.utc).isoformat()}})
    def fail(*args,**kwargs):raise AssertionError('Fresh bundled details must not require network')
    monkeypatch.setattr(item_catalog,'urlopen',fail)
    row=online.get('/items/details?name=Green%20Dragon%20Leather',headers=headers()).json()
    assert 'Dragon'in row['dropped_by'] and row['checked_at'] and row['source_url']
    assert any(t['key']=='imbuement'for t in row['tags'])
