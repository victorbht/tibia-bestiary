import importlib.util
from pathlib import Path

spec=importlib.util.spec_from_file_location('boss_loot_builder',Path(__file__).resolve().parents[2]/'scripts/build_boss_loot_references.py')
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)


def test_extracts_explicit_categories_and_inline_raid_rarity_only():
    text='''{{Infobox_Criatura
| name = Test Boss
| lootcomum = 0-98 [[Gold Coin]]s.
| lootsemiraro = [[Falcon Longsword]].
| lootmuitoraro = [[Falcon Plate]], <!-- [[Not a drop]] --> [[Cobra Hood]].
| lootRaid = [[Skull (Item)|Skull]], [[Bloody Edge]] (muito raro), [[Blood Preservation]] (sempre), [[Vampire Shield]] (raro).
| notes = [[Not a loot item]]
}}'''
    parsed=builder.parse_loot(text)
    rows={r['itemName']:r['rarity']for r in parsed['items']}
    assert rows=={'Gold Coin':'common','Falcon Longsword':'semi-rare','Falcon Plate':'very rare','Cobra Hood':'very rare','Skull (Item)':None,'Bloody Edge':'very rare','Blood Preservation':'always','Vampire Shield':'rare'}
    assert parsed['unparsed_fields']==[]


def test_unknown_templates_are_reported_without_guessing():
    parsed=builder.parse_loot('| lootraro = {{Shared Loot Table|name}}\n| notes = Test')
    assert parsed['items']==[] and parsed['unparsed_fields']==['lootraro']


def test_published_snapshot_has_auditable_unique_bosses_and_valid_categories():
    from app.services.creature_loot import boss_loot_catalog,stored_boss_loot
    catalog=boss_loot_catalog()
    assert len(catalog)>=300
    for name,entry in catalog.items():
        assert name==entry['name'].casefold() and entry['source']=='TibiaWiki BR'
        assert entry['source_revision'] and entry['checked_at']
        assert entry['source_url'].startswith('https://www.tibiawiki.com.br/wiki/')
        if entry['items']:
            data=stored_boss_loot(entry['name'])
            assert len({r['name'].casefold()for r in data['items']})==len(data['items'])
            assert data['rare_count']==sum(row['is_rare']for row in data['items'])
