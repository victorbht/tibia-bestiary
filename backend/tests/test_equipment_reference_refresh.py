import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location('equipment_reference_refresh',Path(__file__).resolve().parents[2]/'scripts/refresh_equipment_catalog.py')
refresh=importlib.util.module_from_spec(spec);spec.loader.exec_module(refresh)

def test_reference_normalization_preserves_limits_elements_and_temporary_state():
    source={'name':'Reference staff','categoryName':'Fist Fighting Weapons','levelRequired':'100','vocation':'monks','armor':None,'defense':'21','defenseMod':'+2','attack':'20','iceAttack':'12','hands':'Two','imbueSlots':'3','upgradeClass':'4','wikiUrl':'https://example.test/item','additionalAttributes':{'entries':[{'key':'resist','value':'physical +5%, fire -10%'},{'key':'charges','value':'100'}]}}
    row=refresh.normalize(source)
    assert row['vocations']==['monk'] and row['level']==100 and row['hands']==2
    assert row['defense_modifier']==2 and row['protections']=={'physical':5,'fire':-10}
    assert row['elemental_attack']=={'ice':12} and row['temporary']
    assert row['armor']is None and row['imbue_slots']==3
    assert refresh.normalize(dict(source,vocation='unknown restriction'))is None
    assert refresh.normalize(dict(source,levelRequired='unknown'))is None
    assert refresh.normalize(dict(source,name='Reference (Replica)'))is None

def test_rods_keep_damage_type_without_inventing_numeric_attack():
    row=refresh.normalize({'name':'Reference Rod','categoryName':'Rods','vocation':'druids','damageType':'Ice','damageRange':'85-105','additionalAttributes':{'entries':[]}})
    assert row['attack']is None and row['damage_type']=='ice' and row['damage_range']=='85-105'
