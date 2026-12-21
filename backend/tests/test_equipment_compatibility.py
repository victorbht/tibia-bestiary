import pytest
from sqlmodel import select
from test_online import online,headers
from test_equipment import gear
from app.main import app
from app.database import get_session
from app.models import Character


def patch(client,slots,**profile):
    return client.patch('/characters/1',headers=headers(),json={**profile,'equipment':gear(slots)})


@pytest.mark.parametrize('vocation,item,slot',[
 ('Knight','Falcon Plate','body'),('Elite Knight','Falcon Plate','body'),
 ('Paladin','Ghost Chestplate','body'),('Royal Paladin','Ghost Chestplate','body'),
 ('Sorcerer','Falcon Wand','weapon'),('Master Sorcerer','Falcon Wand','weapon'),
 ('Druid','Falcon Rod','weapon'),('Elder Druid','Falcon Rod','weapon'),
 ('Monk','Naga Tanko','body'),('Exalted Monk','Naga Tanko','body'),
])
def test_vocation_families_and_promotions_can_save_their_own_catalog_items(online,vocation,item,slot):
    result=patch(online,{slot:{'name':item}},vocation=vocation,level=500)
    assert result.status_code==200,result.text
    saved=result.json()['equipment']['sets'][0]['slots'][slot]
    assert saved['catalog_name']==item and saved['protections_confirmed']


@pytest.mark.parametrize('vocation,item,slot,level',[
 ('Elite Knight','Lion Spellbook','offhand',500),('Elder Druid','Falcon Plate','body',500),
 ('Master Sorcerer','Falcon Rod','weapon',500),('Elder Druid','Falcon Wand','weapon',500),
 ('Paladin','Plain Carving Rod','weapon',500),('Knight','Ornate Carving Wand','weapon',500),
 ('Exalted Monk','Falcon Plate','body',500),('Knight','Falcon Plate','body',299),
 (None,'Plate Armor','body',500),('Knight','Plate Armor','body',0),
 ('Knight','Plate Armor','head',500),('Knight','Not a real item','body',500),
])
def test_save_rejects_incompatible_vocation_level_slot_and_unknown_items(online,vocation,item,slot,level):
    response=patch(online,{slot:{'name':item}},vocation=vocation,level=level)
    assert response.status_code==422,response.text
    assert online.get('/characters/1',headers=headers()).json()['equipment']=={}


def test_generic_items_remain_available_and_legacy_names_cannot_override_catalog_stats(online):
    response=patch(online,{'body':{'name':'a Plate Armor','armor':999,'protections':{'physical':99}}},vocation='Druid',level=100)
    assert response.status_code==200,response.text
    item=response.json()['equipment']['sets'][0]['slots']['body']
    assert item['name']=='Plate Armor' and item['armor']==10 and item['protections']=={}


def test_picker_does_not_offer_missing_vocation_rod_wand_families_to_everyone(online):
    online.patch('/characters/1',headers=headers(),json={'vocation':'Elite Knight','level':500})
    rows=online.get('/characters/1/equipment-options?picker=true',headers=headers()).json()['items']
    assert not any(row['category']in ('Rods','Wands','Fist Fighting Weapons','Quivers')for row in rows)
    assert any(row['name']=='Plate Armor'for row in rows)
    online.patch('/characters/1',headers=headers(),json={'vocation':'Elder Druid'})
    rows=online.get('/characters/1/equipment-options?picker=true',headers=headers()).json()['items']
    assert any(row['name']=='Plain Carving Rod'for row in rows)
    assert not any(row['name']=='Plain Carving Wand'for row in rows)
    assert all(not row['vocations']or 'druid'in row['vocations']for row in rows)


def test_quiver_requires_bow_or_crossbow_and_cannot_bypass_using_generic_two_handed_melee(online):
    response=patch(online,{'weapon':{'name':'Rift Lance'},'offhand':{'name':'Naga Quiver'}},vocation='Royal Paladin',level=500)
    assert response.status_code==422,response.text
    response=patch(online,{'weapon':{'name':'Rift Bow'},'offhand':{'name':'Naga Quiver'}},vocation='Royal Paladin',level=500)
    assert response.status_code==200,response.text


def test_legacy_incompatible_set_is_reported_and_can_be_deactivated_without_losing_its_data(online):
    sessions=app.dependency_overrides[get_session]();session=next(sessions)
    try:
        char=session.get(Character,1);char.vocation='Elder Druid';char.level=500
        char.equipment=gear({'body':{'name':'Falcon Plate','armor':18,'protections':{'physical':12},'protections_confirmed':True}})
        session.add(char);session.commit()
    finally:sessions.close()
    options=online.get('/characters/1/equipment-options?picker=true',headers=headers()).json()
    assert options['issues'][0]['name']=='Falcon Plate'
    before=online.get('/characters/1',headers=headers()).json()['equipment']
    assert patch(online,before['sets'][0]['slots']).status_code==422
    before['sets'][0]['slots']['body']['enabled']=False
    saved=online.patch('/characters/1',headers=headers(),json={'equipment':before})
    assert saved.status_code==200,saved.text
    assert saved.json()['equipment']['sets'][0]['slots']['body']['enabled']is False
    assert online.get('/characters/1/equipment-options?picker=true',headers=headers()).json()['issues']==[]


def test_character_creation_checks_equipment_and_a_profile_change_in_same_request_uses_new_vocation(online):
    response=online.post('/characters',headers=headers(),json={'name':'Invalid set','vocation':'Sorcerer','level':500,'equipment':gear({'body':{'name':'Falcon Plate'}})})
    assert response.status_code==422
    assert patch(online,{'body':{'name':'Falcon Plate'}},vocation='Knight',level=500).status_code==200
    assert patch(online,{'body':{'name':'Falcon Plate'}},vocation='Druid',level=500).status_code==422
    assert online.get('/characters/1',headers=headers()).json()['vocation']=='Knight'


def test_changing_vocation_or_lowering_level_cannot_leave_an_active_incompatible_set(online):
    assert patch(online,{'body':{'name':'Falcon Plate'}},vocation='Knight',level=300).status_code==200
    assert online.patch('/characters/1',headers=headers(),json={'vocation':'Druid'}).status_code==422
    assert online.patch('/characters/1',headers=headers(),json={'level':299}).status_code==422
    assert online.get('/characters/1',headers=headers()).json()['vocation']=='Knight'
    assert online.patch('/characters/1',headers=headers(),json={'level':301}).status_code==200


@pytest.mark.parametrize('vocation',['Knight','Paladin','Sorcerer','Druid','Monk'])
def test_presets_are_real_compatible_sets_and_do_not_override_the_character_level(online,vocation):
    from app.services.equipment_presets import presets_for
    from app.services.equipment_validation import validate_character_equipment
    from app.models import Character
    from app.services.equipment_customization import customization_options
    presets=presets_for(Character(name='Preset',vocation=vocation,level=500))
    assert len(presets)>=2
    for preset in presets:
        slots={row['slot']:{'name':row['name'],'catalog_name':row['name']}for row in preset['items']}
        value=validate_character_equipment(gear(slots),vocation,500)
        assert value['sets'][0]['slots']
        assert preset['source_url'].startswith('https://')
    low=presets_for(Character(name='Low',vocation=vocation,level=10))
    assert all(not row['available']for row in low)


def test_item_specific_imbuement_potency_and_family_restrictions_are_enforced(online):
    assert patch(online,{'head':{'name':'Falcon Coif','catalog_name':'Falcon Coif','imbuements':[{'name':'Epiphany','rank':2}]}},vocation='Knight',level=300).status_code==200
    response=patch(online,{'head':{'name':'Falcon Coif','catalog_name':'Falcon Coif','imbuements':[{'name':'Epiphany','rank':3}]}},vocation='Knight',level=300)
    assert response.status_code==422
    response=patch(online,{'head':{'name':'Zaoan Helmet','catalog_name':'Zaoan Helmet','imbuements':[{'name':'Epiphany','rank':1}]}},vocation='Knight',level=300)
    assert response.status_code==422
