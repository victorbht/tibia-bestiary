from dataclasses import replace
from test_online import online,headers
from app.main import app
from app.database import get_session
from app.models import Boss
from app.services import item_farming as farming
from app.services.hunt_planner import HuntSpot,SpotCreature


def test_exact_matches_deduplicated_hunts_and_missing_drops(online,monkeypatch):
    spot=HuntSpot('test','Test cave','Test location','100+','Quest required',(),'alta','https://example.com/reference',(SpotCreature('Dragon','alta'),SpotCreature('Dragon Lord','média')))
    monkeypatch.setattr(farming,'HUNT_SPOTS',(spot,replace(spot,slug='low',confidence='baixa'),replace(spot,slug='generic',source='Base curada beta')))
    monkeypatch.setattr(farming,'map_point_for_spot',lambda slug:None)
    with next(app.dependency_overrides[get_session]()) as session:
        result=farming.farming_locations(session,[' DRAGON ','dragon (Creature)','Dragon Lord','Unknown Boss'])
    assert result['creature_count']==3 and result['mapped_creature_count']==2
    assert result['hunt_count']==1
    hunt=result['hunts'][0]
    assert len(hunt['creatures'])==2 and hunt['access_notes']=='Quest required'
    assert hunt['map_point'] is None and hunt['source_urls']==['https://example.com/reference']
    missing=next(c for c in result['creatures'] if c['name']=='Unknown Boss')
    assert missing['hunt_count']==0 and missing['image_url'] is None
    assert not any(c['name']=='Dragon Lord'and c['kind']=='creature'for c in result['creatures'])


def test_boss_identity_and_empty_references(online):
    with next(app.dependency_overrides[get_session]()) as session:
        boss=session.get(Boss,1);boss.image_url='https://example.com/scarlett.gif';session.add(boss);session.commit()
        result=farming.farming_locations(session,['Scarlett Etzel (Boss)'])
        assert result['creatures'][0]['kind']=='boss'
        assert result['creatures'][0]['image_url']==boss.image_url
        assert farming.farming_locations(session,[])['hunts']==[]
        assert farming.farming_locations(session,['Dragon L'])['hunts']==[]


def test_public_item_endpoint_links_only_catalogued_drop_creatures(online):
    assert online.get('/items/details?name=Green%20Dragon%20Leather').status_code==401
    a=online.get('/items/details?name=Green%20Dragon%20Leather',headers=headers())
    assert a.status_code==200,a.text
    result=a.json()['farming']
    assert result['hunt_count']>0
    assert any(c['name']=='Dragon'for c in result['creatures'])
    for hunt in result['hunts']:
        assert hunt['recommended_level'] and hunt['access_notes']
        assert all(c['name'].casefold() in {farming.creature_key(n)for n in a.json()['dropped_by']}for c in hunt['creatures'])
    b=online.get('/items/details?name=Green%20Dragon%20Leather',headers=headers('bob'))
    assert a.json()['farming']==b.json()['farming']
    assert 'owner_id'not in str(result) and 'character_id'not in str(result)


def test_verified_map_points_are_preserved(online):
    response=online.get('/items/details?name=Ape%20Fur',headers=headers())
    assert response.status_code==200,response.text
    mapped=[h for h in response.json()['farming']['hunts'] if h['map_point']]
    assert mapped and all({'x','y','z'}<=set(h['map_point'])for h in mapped)
