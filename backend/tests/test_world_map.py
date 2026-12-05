from test_online import online,headers
from app.services.world_map import CATALOG, map_catalog, map_point_for_spot
from app.services.hunt_spots import available_spots


def test_coordinates_are_traceable_and_unknown_spots_are_not_guessed():
    points=CATALOG['points']
    assert len(points)==22 and len({p['id'] for p in points})==22
    for point in points:
        assert 31744<=point['x']<34304 and 30976<=point['y']<33024 and 0<=point['z']<=15
        assert all(type(point[k]) is int for k in ('x','y','z'))
        assert point['source'].startswith('https://github.com/tibiamaps/') and point['note']
    p=map_point_for_spot('warzone-1');assert (p['x'],p['y'],p['z'])==(33013,31880,9)
    assert map_point_for_spot('unknown-spot') is None
    assert map_point_for_spot('formorgar-mines-floor-8')['z']==6  # entrance, not the hunt floor
    data=map_catalog();allowed={s.slug for s in available_spots()}
    assert data['mapped_spots']==13
    assert all(s['slug'] in allowed for p in data['points'] for s in p['spots'])
    assert not any('kills' in c for p in data['points'] for s in p['spots'] for c in s['creatures'])


def test_map_catalog_requires_login_online_but_not_a_character(online):
    assert online.get('/world-map').status_code==401
    result=online.get('/world-map',headers=headers())
    assert result.status_code==200,result.text
    assert online.get('/world-map',headers=headers('bob')).json()==result.json()
    assert 'owner_id' not in result.text and 'Alice Char' not in result.text


def test_planner_and_quest_checklist_share_verified_coordinates(online):
    from app.main import app
    from app.database import get_session
    from app.models import Creature
    for session in app.dependency_overrides[get_session]():
        session.add(Creature(id=100,name='Vampire',kills_required=1000,charm_points=25));session.commit()
    result=online.get('/characters/1/hunt-planner/100',headers=headers()).json()
    spot=next(s for s in result['suggestions'] if s['slug']=='edron-vampire-crypt')
    assert spot['map_point']['x']==33109 and spot['map_point']['z']==7
    checklist=online.get('/characters/1/quests',headers=headers()).json()
    points=[p for q in checklist['quests'] for m in q['milestones'] for p in m['map_spots']]
    assert any(p['spot_slug']=='formorgar-mines-floor-2' for p in points)
    assert all(map_point_for_spot(p['spot_slug'])['id']==p['id'] for p in points)
    assert online.get('/characters/1/quests',headers=headers('bob')).status_code==404
