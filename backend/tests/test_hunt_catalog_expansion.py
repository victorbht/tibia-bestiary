"""Reference coverage, access isolation and stable slugs for the hunt expansion."""
import json
from pathlib import Path
from collections import Counter
from test_online import online,headers
from app.main import app
from app.database import get_session
from app.models import Creature
from app.services.hunt_planner import HUNT_SPOTS,HUNT_CATALOG_EXPANSION
from app.services.hunt_spots import available_spots
from app.services.hunt_service import normalize_name
from app.services.quest_catalog import MILESTONES,SPOT_REQUIREMENTS,SPOT_CONDITIONS
from app.services.world_map import map_point_for_spot


def test_expansion_uses_real_unique_spots_and_catalogue_names():
    catalog=json.loads((Path(__file__).resolve().parents[1]/'catalog.json').read_text())
    names={normalize_name(c['name']) for c in catalog['creatures']}
    assert all(n==1 for n in Counter(s.slug for s in HUNT_SPOTS).values())
    available={s.slug:s for s in available_spots()}
    for row in (*HUNT_CATALOG_EXPANSION['spots'],*HUNT_CATALOG_EXPANSION['updates']):
        spot=available[row['slug']]
        assert 'https://' in spot.source and 'Base curada beta' not in spot.source
        assert spot.location and spot.recommended_level and spot.access_notes
        assert len({normalize_name(c.name)for c in spot.creatures})==len(spot.creatures)
        assert all(normalize_name(c.name)in names for c in spot.creatures)
        assert all(c.density in ('principal','alta','média','baixa','não aferida')for c in spot.creatures)
        assert all(r in MILESTONES for r in SPOT_REQUIREMENTS.get(spot.slug,[]))


def test_soul_war_wings_are_separate_and_bosses_are_not_regular_targets():
    spots={s.slug:s for s in HUNT_SPOTS}
    inferno={c.name for c in spots['soul-war-claustrophobic-inferno'].creatures}
    mirrored=spots['soul-war-mirrored-nightmare']
    assert inferno=={'Brachiodemon','Infernal Demon','Infernal Phantom'}
    assert 'Many Faces' in {c.name for c in mirrored.creatures}
    assert not inferno.intersection(c.name for c in mirrored.creatures)
    assert 'transforma' in mirrored.access_notes and 'Taints' in mirrored.access_notes
    assert not any('Goshnar' in c.name for s in HUNT_SPOTS if s.slug.startswith('soul-war-') for c in s.creatures)


def test_conditional_respawns_never_claim_permanent_availability():
    assert 'world change' in next(s for s in HUNT_SPOTS if s.slug=='port-hope-chakoya-iceberg').tags
    assert SPOT_CONDITIONS['port-hope-chakoya-iceberg']
    assert SPOT_CONDITIONS['tiquanda-dworc-camp-world-change']
    assert 'secret-library:library' in SPOT_REQUIREMENTS['secret-library-energy']
    assert 'within-tides:marapur' in SPOT_REQUIREMENTS['marapur-naga-temple']
    assert map_point_for_spot('secret-library-energy')is None # Never invent an entrance.
    point=map_point_for_spot('falcon-bastion')
    assert (point['x'],point['y'],point['z'])==(33369,31341,7)
    assert 'referência' in point['note']


def test_new_species_are_resolved_by_the_planner_and_existing_slugs_survive(online):
    for session in app.dependency_overrides[get_session]():
        session.add_all([Creature(id=6500+i,name=name,kills_required=2500,charm_points=50)for i,name in enumerate(['Naga Warrior','Naga Archer','Makara'])]);session.commit()
    result=online.get('/characters/1/hunt-planner/6500',headers=headers())
    assert result.status_code==200,result.text
    spot=next(s for s in result.json()['suggestions']if s['slug']=='marapur-naga-temple')
    assert {c['name']for c in spot['creatures']}=={'Naga Warrior','Naga Archer','Makara'}
    assert spot['map_point']is None
    spots={s.slug:s for s in HUNT_SPOTS}
    assert {'Cult Scholar','Cult Enforcer'}<={c.name for c in spots['carlin-cults-of-tibia'].creatures}
    assert 'https://' in spots['port-hope-coryms'].source


def test_review_keeps_triggered_and_regular_variants_separate():
    spots={s.slug:s for s in HUNT_SPOTS}
    regular=spots['radiant-skyhold-regular']
    devoted=spots['radiant-skyhold-devoted']
    assert all(not c.name.startswith('Devoted ')for c in regular.creatures)
    assert all(c.name.startswith('Devoted ')for c in devoted.creatures)
    assert 'Phosphorus' in devoted.access_notes
    for slug in ('radiant-skyhold-devoted','edron-mad-mage-servant-waves',
                 'venore-little-corym-daily','seacrest-renegade-quaras',
                 'cake-golems-thais','cake-golems-carlin'):
        assert SPOT_CONDITIONS[slug]
    renegades={c.name for c in spots['seacrest-renegade-quaras'].creatures}
    assert len(renegades)==5 and all(n.startswith('Renegade Quara ')for n in renegades)
    assert 'Island Troll' not in {c.name for c in spots['folda-winter-creatures'].creatures}
    assert 'Island Troll' in {c.name for c in spots['goroma-island-trolls'].creatures}
    assert '20 horas' in spots['venore-little-corym-daily'].access_notes


def test_remaining_species_review_preserves_phase_and_transformation_boundaries():
    spots={s.slug:s for s in HUNT_SPOTS}
    assert {c.name for c in spots['horestis-tomb-without-curse'].creatures}=={
        'Crypt Defiler','Grave Robber','Honour Guard','Squidgy Slime'}
    assert 'inativa' in ' '.join(SPOT_CONDITIONS['horestis-tomb-without-curse'])
    for slug in ('first-dragon-lair-iii','first-dragon-lair-iv',
                 'iksupan-sacred-waters-cursed-apes','jaccus-raging-fire-lava-trial',
                 'fiehonja-stage-three-manta-rays','dark-grounds-sights',
                 'thais-kingsday-troll-guards','factory-minotaur-invaders'):
        assert SPOT_CONDITIONS[slug]
    assert {c.name for c in spots['first-dragon-lair-iii'].creatures}=={'Ice Dragon'}
    assert {c.name for c in spots['first-dragon-lair-iv'].creatures}=={'Haunted Dragon'}
    assert 'Ritualwater' in spots['iksupan-sacred-waters-cursed-apes'].access_notes
    assert '30 segundos' in spots['tainted-caves-redeemed-souls'].access_notes
    assert 'Vicious Ink Splash' not in {c.name for c in spots['fields-of-glory-ink-splash-cave'].creatures}
    assert 'Greater Energy Elemental' not in {c.name for c in spots['ankrahmun-energy-elemental-ledges'].creatures}
    assert '300 votos' in spots['underground-factory-walkers'].access_notes
