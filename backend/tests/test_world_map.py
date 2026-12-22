from test_online import online,headers
from app.services.world_map import CATALOG, map_catalog, map_point_for_spot
from app.services.hunt_spots import available_spots


def test_coordinates_are_traceable_and_unknown_spots_are_not_guessed():
    points=CATALOG['points']
    assert len(points)>=49 and len({p['id'] for p in points})==len(points)
    for point in points:
        assert 31744<=point['x']<34304 and 30976<=point['y']<33024 and 0<=point['z']<=15
        assert all(type(point[k]) is int for k in ('x','y','z'))
        assert point['source'].startswith(('https://github.com/tibiamaps/','https://www.tibiawiki.com.br/wiki/','https://tibiawatch.com/respawns/','https://tibia.gg/en/wiki/')) and point['note']
    p=map_point_for_spot('warzone-1');assert (p['x'],p['y'],p['z'])==(33013,31880,9)
    assert map_point_for_spot('unknown-spot') is None
    assert map_point_for_spot('formorgar-mines-floor-8')['z']==6  # entrance, not the hunt floor
    data=map_catalog();allowed={s.slug for s in available_spots()}
    assert data['mapped_spots']==len({s['slug'] for p in data['points'] for s in p['spots']})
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


def test_personal_map_targets_are_owned_and_never_mix_characters(online):
    assert online.get('/characters/1/world-map').status_code==401
    assert online.get('/characters/1/world-map',headers=headers('bob')).status_code==404
    online.put('/characters/1/hunt-planner/weekly/targets',headers=headers(),json={'creature_ids':[1]})
    online.put('/characters/2/hunt-objectives/1',headers=headers('bob'))
    own=online.get('/characters/1/world-map',headers=headers()).json()
    theirs=online.get('/characters/2/world-map',headers=headers('bob')).json()
    assert own=={'character_id':1,'weekly_ids':[1],'objective_ids':[]}
    assert theirs=={'character_id':2,'weekly_ids':[],'objective_ids':[1]}
    online.put('/characters/1/hunt-objectives/1',headers=headers())
    assert online.get('/characters/1/world-map',headers=headers()).json()['objective_ids']==[1]
    online.put('/characters/1/hunt-planner/weekly/targets',headers=headers(),json={'creature_ids':[]})
    assert online.get('/characters/1/world-map',headers=headers()).json()['weekly_ids']==[]
    assert online.get('/characters/999/world-map',headers=headers()).status_code==404


def test_new_verified_markers_and_source_paths():
    assert map_point_for_spot('kazordoon-mini-otherworld-instables')['x']==32541
    assert map_point_for_spot('outlaw-camp-misguided-hideout')['y']==32266
    assert map_point_for_spot('yalahar-factory-war-golems')['z']==7
    assert map_point_for_spot('lower-spike-bestiary')['z']==11
    assert map_point_for_spot('banuta-floor-8-souleaters')['z']==7
    for point in CATALOG['points']:
        if point['kind']=='hunt':
            assert point['source'].endswith('/data/markers.json') or (point['id'].startswith('reference-') and point['source'].startswith('https://tibia.gg/en/wiki/') and 'Ponto de referência' in point['note']) or point['source'] in {
                'https://tibiawatch.com/respawns/e34-carnisylvan',
                'https://www.tibiawiki.com.br/wiki/The_Secret_Library_Quest',
                'https://tibia.gg/en/wiki/arena-and-zoo-quarter',
                'https://tibia.gg/en/wiki/magician-quarter-research-centre',
                'https://www.tibiawiki.com.br/wiki/Northern_Terramite_Tunnels',
                'https://www.tibiawiki.com.br/wiki/Southern_Terramite_Tunnels',
                'https://www.tibiawiki.com.br/wiki/Rattica_Outskirts',
                'https://www.tibiawiki.com.br/wiki/Rattica_Underbelly',
                'https://www.tibiawiki.com.br/wiki/Rattica_Warrens',
                'https://www.tibiawiki.com.br/wiki/Greed_Dimension',
            }


def test_travel_points_are_explicit_and_keep_distinct_hunting_accesses():
    p=map_point_for_spot('drowned-library')
    assert (p['x'],p['y'],p['z'])==(33478,31312,7)
    assert 'Gray Beach' in p['name'] and 'teleport' in p['name']
    assert 'Depois da chegada' in p['note'] and 'world change' in p['note']
    boat=map_point_for_spot('isle-of-the-kings-catacombs')
    assert 'embarque' in boat['name'] and 'não a entrada' in boat['note']
    assert map_point_for_spot('lions-rock')['z']==7
    assert map_point_for_spot('darashia-lion-sanctum')['z']==5
    assert map_point_for_spot('tiquanda-water-elementals-west')['x']==32560
    assert map_point_for_spot('tiquanda-water-elementals-south')['x']==32679
    assert map_point_for_spot('hidden-lizard-temple')['x']==31936
    assert map_point_for_spot('gnomegate-crystal-grounds')['z']==10


def test_terramite_hunts_and_both_southern_entrances_are_discoverable(online):
    from app.main import app
    from app.database import get_session
    from app.models import Creature
    for session in app.dependency_overrides[get_session]():
        session.add(Creature(id=110,name='Terramite',kills_required=500,charm_points=15));session.commit()
    suggestions=online.get('/characters/1/hunt-planner/110',headers=headers()).json()['suggestions']
    northern=next(s for s in suggestions if s['slug']=='northern-terramite-tunnels')
    southern=next(s for s in suggestions if s['slug']=='southern-terramite-tunnels')
    assert (northern['map_point']['x'],northern['map_point']['y'],northern['map_point']['z'])==(33113,32482,7)
    assert (southern['map_point']['x'],southern['map_point']['y'],southern['map_point']['z'])==(33103,32698,7)
    data=online.get('/world-map',headers=headers()).json()
    entrances=[p for p in data['points'] if any(s['slug']=='southern-terramite-tunnels'for s in p['spots'])]
    assert {(p['x'],p['y'],p['z'])for p in entrances}=={(33103,32698,7),(32975,32686,7)}
    assert all(any(c['name']=='Terramite'for s in p['spots']for c in s['creatures'])for p in entrances)
    assert data['mapped_spots']==len({s['slug']for p in data['points']for s in p['spots']})


def test_darashia_minotaurs_and_putrid_mummies_are_distinct_verified_spots_with_access():
    spots={s.slug:s for s in available_spots()}
    minos=spots['darashia-minotaurs'];mummies=spots['darashia-caverna-exanima']
    assert 'Dark Pyramid'in minos.name and 'Putrid Mummies'in mummies.name
    assert {c.name for c in minos.creatures}=={'Minotaur','Minotaur Archer','Minotaur Guard','Minotaur Mage','Mummy'}
    assert {c.name for c in mummies.creatures}=={'Putrid Mummy','Bonebeast','Giant Spider'}
    assert 'Angelo'in mummies.access_notes
    point=map_point_for_spot(minos.slug)
    assert (point['x'],point['y'],point['z'])==(33307,32286,7)
    assert map_point_for_spot(mummies.slug)['id']==point['id']
