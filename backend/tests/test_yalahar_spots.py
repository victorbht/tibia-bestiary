from app.services.hunt_spots import available_spots
from app.services.world_map import map_point_for_spot
from app.services.quest_catalog import SPOT_REQUIREMENTS

def test_cults_keep_identity_and_are_discoverable():
    spot=next(s for s in available_spots()if s.slug=='yalahar-magician-research-centre')
    assert 'Cults' in spot.name
    assert {c.name for c in spot.creatures}=={'Novice of the Cult','Acolyte of the Cult','Adept of the Cult','Enlightened of the Cult'}
    assert 'Serpent Spawn' in spot.access_notes
    assert map_point_for_spot(spot.slug)['x']==32826

def test_arena_routes_do_not_mix_surface_animals_and_dangerous_floors():
    spots={s.slug:s for s in available_spots()}
    names=lambda slug:{c.name for c in spots[slug].creatures}
    assert names('yalahar-arena-ground')=={'Gladiator','Mutated Rat'}
    assert 'Undead Gladiator' in names('yalahar-arena-upper')
    assert 'Nightmare Scion' not in names('yalahar-arena-upper')
    assert {'Tiger','Terror Bird','Panda'}<=names('yalahar-zoo-exterior')
    assert not {'Dragon Lord','Hydra','Behemoth'}&names('yalahar-zoo-exterior')
    assert {'Dragon Lord','Hydra','Behemoth'}<=names('yalahar-zoo-elevated')
    for slug in ('yalahar-arena-ground','yalahar-arena-upper','yalahar-zoo-exterior','yalahar-zoo-elevated'):
        assert map_point_for_spot(slug)['z']==7
        assert SPOT_REQUIREMENTS[slug]==['way-yalahar:city']
        assert 'http' in spots[slug].source
