import pytest
from pydantic import ValidationError
from test_online import online,headers
from app.schemas.equipment import CharacterEquipment,EquipmentItem
from app.services.equipment_attacks import attack_elements

def gear(slots=None):
    return {'active_id':'test','sets':[{'id':'test','name':'Meu conjunto','slots':slots or {'body':{'name':'Armor','armor':15,'protections':{'physical':8},'protections_confirmed':True}}}]}

def test_gear_persists_is_private_and_preserved_by_other_edits(online):
    saved=online.patch('/characters/1',headers=headers(),json={'equipment':gear()})
    assert saved.status_code==200,saved.text
    assert saved.json()['equipment']['sets'][0]['slots']['body']['armor']==15
    assert online.patch('/characters/1',headers=headers(),json={'level':200}).json()['equipment']==saved.json()['equipment']
    assert online.patch('/characters/1',headers=headers('bob'),json={'equipment':{}}).status_code==404
    assert online.get('/characters/1',headers=headers('bob')).status_code==404
    assert online.get('/characters/1/equipment-advice/venore-swamp',headers=headers('bob')).status_code==404
    assert 'equipment' not in online.get('/online/profiles/1',headers=headers('bob')).json().get('character',{})

@pytest.mark.parametrize('value',[{'active_id':'missing'},{'sets':[{'id':'a','name':'a'},{'id':'a','name':'b'}]},gear({'body':{'name':'x','armor':True}}),gear({'body':{'name':'x','protections':{'fire':101}}}),gear({'body':{'name':'x','protections':{'fire':True}}}),gear({'body':{'name':'x','protections':{'fake':10}}}),gear({'body':{'name':'x','hands':True}}),gear({'weapon':{'name':'x','hands':2},'offhand':{'name':'shield'}})])
def test_invalid_gear_is_rejected(online,value):
    assert online.patch('/characters/1',headers=headers(),json={'equipment':value}).status_code==422
    assert online.get('/characters/1',headers=headers()).json()['equipment']=={}

def test_two_handed_quiver_and_inactive_offhand_are_valid():
    CharacterEquipment.model_validate(gear({'weapon':{'name':'bow','hands':2},'offhand':{'name':'quiver','offhand_kind':'quiver'}}))
    CharacterEquipment.model_validate(gear({'weapon':{'name':'sword','hands':2},'offhand':{'name':'shield','enabled':False}}))
    with pytest.raises(ValidationError): EquipmentItem(name='x',protections={'fire':float('nan')})

def test_attacks_use_explicit_confirmed_fields_not_resistance_or_ability_text():
    assert attack_elements('{{Max Damage|physical=120|fire=310|ice=0|earth=100?|death=?|holy=-1}}')==['fire','physical']
    assert attack_elements('physicalDamageModifier=100; fire=100; Fire Wave')==[]
    assert attack_elements(None)==[]

def test_hunt_advice_includes_all_respawn_creatures_and_marks_missing(online,monkeypatch):
    from app.services import equipment_advice
    def source(name,hour):
        if name=='Tarantula': return {'attack_elements':['physical','earth'],'source_url':'https://example.test/tarantula','updated_at':None},()
        raise ValueError('unavailable')
    monkeypatch.setattr(equipment_advice,'_cached_details',source)
    response=online.get('/characters/1/equipment-advice/port-hope-tarantulas',headers=headers())
    assert response.status_code==200,response.text
    result=response.json();assert result['elements']==['earth','physical']
    assert set(result['missing'])=={'Spider','Poison Spider'}
    assert len(result['creatures'])==3
    assert online.get('/characters/1/equipment-advice/unknown',headers=headers()).status_code==404

def test_snapshot_equipment_roundtrip(online):
    from datetime import datetime,timezone,timedelta
    data={'schema_version':1,'source':'tibia-bestiary-tracker','exported_at':(datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat(),'character':{'name':'Equipped Import','equipment':gear()},'bestiary':{'items':[]}}
    preview=online.post('/online/imports/preview',headers=headers(),json=data)
    assert preview.status_code==200,preview.text
    result=online.post('/online/imports/confirm',headers=headers(),json={**data,'fingerprint':preview.json()['fingerprint'],'guild_public':False})
    assert result.status_code==200,result.text
    assert result.json()['character']['equipment']['sets'][0]['slots']['body']['protections']=={'physical':8}
