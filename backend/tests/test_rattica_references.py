from sqlmodel import Session,SQLModel,create_engine,select
from app.models import Character,Creature,Boss,BestiaryProgress,BosstiaryProgress
from app.services.rattica_reference import DATA,apply_catalog
from app.services.creature_loot import get_creature_loot
from app.services.boss_details import get_boss_details,get_creature_combat
from app.services.item_catalog import EQUIPMENT,quest_links,details
from app.services.item_relevance import item_relevance
from app.services.item_market import item_npc_values
from app.services.hunt_service import resolve_item_sprite_url
from app.services.hunt_planner import HUNT_SPOTS
from app.services.quest_catalog import BY_SLUG,BOSS_REQUIREMENTS
from app.services.world_map import map_point_for_spot


def test_reviewed_catalog_refresh_keeps_identity_and_player_progress():
    engine=create_engine('sqlite://');SQLModel.metadata.create_all(engine)
    with Session(engine)as session:
        session.add(Character(id=1,name='Existing',level=470,equipment={'private':'preserved'}))
        session.add(Creature(id=400,name='Giant Rat',kills_required=999))
        session.add(Boss(id=500,name='The Greedking',category='Bane'))
        session.commit()
        session.add(BestiaryProgress(character_id=1,creature_id=400,kills=42))
        session.add(BosstiaryProgress(character_id=1,boss_id=500,kills=7));session.commit()
        apply_catalog(session);session.commit();apply_catalog(session);session.commit()
        assert len(session.exec(select(Creature)).all())==6
        assert len(session.exec(select(Boss)).all())==4
        assert session.get(Creature,400).kills_required==2500
        assert session.get(Boss,500).category=='Archfoe'
        assert session.exec(select(BestiaryProgress)).one().kills==42
        assert session.exec(select(BosstiaryProgress)).one().kills==7
        assert session.get(Character,1).equipment=={'private':'preserved'}
        assert not session.exec(select(Boss).where(Boss.name=='Rattila')).all()
        for row in session.exec(select(Creature)).all():
            assert (row.stage_1_kills,row.stage_2_kills,row.stage_3_kills,row.charm_points)==(100,1000,2500,50)


def test_drops_and_portuguese_boss_references_work_without_external_calls(monkeypatch):
    monkeypatch.setattr('app.services.creature_loot.urlopen',lambda *a,**k:(_ for _ in ()).throw(AssertionError('External lookup')))
    for boss in ['Ratasha','Rathilda','Rathena','The Greedking']:
        ref=get_boss_details(boss)
        assert ref['text_language']=='pt-BR' and ref['strategy'] and ref['hitpoints']>0
        assert ref['resistances']=={} # Current BR template neutral placeholders are not confirmed weaknesses.
        loot=get_creature_loot(boss)
        assert loot['reference_note'] and loot['rare_count']>0
    rare={r['name']for r in get_creature_loot('The Greedking')['items']if r['is_rare']}
    assert {'Cheesy Stylish Ratmobile Key','Black Rat Quiver','Ratguard',"Greedking's Crown"}<=rare
    assert 'Greed Backpack' not in {r['name']for r in get_creature_loot('The Greedking')['items']}
    assert get_creature_combat('Giant Rat')['resistances']['physicalPercent']==110
    assert {'Rat Tail','Rat Teeth','Labyrinth Voucher'}<={r['name']for r in get_creature_loot('Giant Rat')['items']}


def test_items_preserve_source_drops_uses_vocations_and_charges(monkeypatch):
    engine=create_engine('sqlite://');SQLModel.metadata.create_all(engine)
    monkeypatch.setattr('app.services.item_catalog.urlopen',lambda *a,**k:(_ for _ in ()).throw(AssertionError('External lookup')))
    with Session(engine)as session:
        voucher=details(session,'Labyrinth Voucher')
        assert voucher['dropped_by']==['Giant Rat'] and voucher['image_url']
        backpack=details(session,'Greed Backpack')
        assert backpack['dropped_by']==[] and 'Greed Monger'in backpack['notes']
        for item in ['Wheel of Cheese','Cheese of Rot','Condensed Greed','Pact of Greed','Musk Catcher']:
            assert any(t['key']=='quest'for t in item_relevance(item))
            assert quest_links(item)[0]['slug']=='i-smell-a-rat'
        npc=item_npc_values(session,["Greedking's Crown",'Wheel of Cheese'])
        assert npc["greedking's crown"]['unit_npc_value']==300000
        assert npc['wheel of cheese']['npc_sale_only']is False
        assert npc['wheel of cheese']['npc_buyers']==['Yasir']
    assert EQUIPMENT['ratguard']['vocations']==['knight'] and EQUIPMENT['ratguard']['protections']=={'physical':3,'death':3}
    assert EQUIPMENT['arcane ratbook']['vocations']==['sorcerer']
    assert EQUIPMENT['verdant ratbook']['vocations']==['druid']
    assert EQUIPMENT['black rat quiver']['level']==150
    assert EQUIPMENT["leviathan's amulet"]['charges']=='5' and EQUIPMENT["leviathan's amulet"]['temporary']
    assert resolve_item_sprite_url('a Musk Catcher')
    assert not {'Greed Marks','Piece of Ratvice','Ratstorative Potion'}&{row['name']for row in DATA['items']}


def test_quest_optional_access_hunts_and_map_are_distinct():
    quest=BY_SLUG['i-smell-a-rat']
    assert len(quest['milestones'])==9 and quest['required_level']is None
    assert BOSS_REQUIREMENTS['the greedking']==['i-smell-a-rat:aristocrats']
    spots={s.slug:s for s in HUNT_SPOTS}
    assert {c.name for c in spots['rattica-outskirts'].creatures}=={'Giant Rat'}
    assert {c.name for c in spots['greed-dimension'].creatures}=={'Greed Elemental','Greedweaver','Greater Greed'}
    for slug in ['rattica-outskirts','rattica-underbelly','rattica-warrens','greed-dimension']:
        assert map_point_for_spot(slug) and spots[slug].confidence=='alta'


def test_hunt_analyser_matches_new_catalog_without_counting_rattila_as_bosstiary():
    from app.services.hunt_service import build_hunt_preview
    engine=create_engine('sqlite://');SQLModel.metadata.create_all(engine)
    with Session(engine)as session:
        session.add(Character(id=1,name='Existing'));apply_catalog(session);session.commit()
        preview=build_hunt_preview(session,1,'Killed Monsters:\n 10x giant rat\n 3x greedcarrier rat\n 2x greater greed\n 1x ratasha\n 1x the greedking\n 1x rattila\nLooted Items:',check_overlap=False)
        rows={row['name'].casefold():row for row in preview['items']}
        assert rows['giant rat']['matched'] and rows['greater greed']['matched']
        assert rows['ratasha']['catalog']=='bosstiary' and rows['the greedking']['catalog']=='bosstiary'
        assert rows['rattila']['matched']is False
        assert session.exec(select(BestiaryProgress)).all()==[]
        assert session.exec(select(BosstiaryProgress)).all()==[]
