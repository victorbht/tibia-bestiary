from test_online import online,headers
from app.main import app
from app.database import get_session
from app.models import Creature
from app.services.hunt_planner import HUNT_SPOTS
from app.services.world_map import map_catalog,map_point_for_spot
from app.services.quest_catalog import SPOT_CONDITIONS

VARIANTS={
 'forsaken-mine-rorcs':{'Rorc'},
 'forsaken-mine-forest-furies':{'Forest Fury','Leaf Golem','Wilting Leaf Golem'},
 'forsaken-mine-cyclopes':{'Cyclops','Cyclops Drone','Cyclops Smith'},
 'forsaken-mine-lost-dwarves':{'Lost Basher','Lost Husher','Lost Thrower','Drillworm'},
}
def test_variants_are_separate_conditional_and_share_one_verified_entrance():
    spots={s.slug:s for s in HUNT_SPOTS}
    for slug,names in VARIANTS.items():
        spot=spots[slug]
        assert {c.name for c in spot.creatures}==names
        assert 'world change'in spot.tags and 'server save'in spot.access_notes
        assert SPOT_CONDITIONS[slug]
        p=map_point_for_spot(slug)
        assert (p['x'],p['y'],p['z'])==(32653,31732,7)
    points=[p for p in map_catalog()['points'] if any(s['slug']in VARIANTS for s in p['spots'])]
    assert len(points)==1 and {s['slug']for s in points[0]['spots']}==set(VARIANTS)

def test_planner_never_combines_creatures_from_different_rotations(online):
    ids={}
    for session in app.dependency_overrides[get_session]():
        for i,name in enumerate(sorted(set.union(*VARIANTS.values())),200):
            session.add(Creature(id=i,name=name,kills_required=500,charm_points=15));ids[name]=i
        session.commit()
    for target,cid in ids.items():
        response=online.get(f'/characters/1/hunt-planner/{cid}',headers=headers())
        assert response.status_code==200,response.text
        matched=[s for s in response.json()['suggestions']if s['slug']in VARIANTS]
        assert len(matched)==1
        assert {c['name']for c in matched[0]['creatures']}==next(names for names in VARIANTS.values()if target in names)
        assert matched[0]['map_point']['id']=='forsaken-mine'
    checklist=online.get('/characters/1/quests',headers=headers()).json()
    for slug in VARIANTS:
        assert checklist['spot_access'][slug]['status']=='conditional'
