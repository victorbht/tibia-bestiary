import pytest
from sqlmodel import select
from app.database import get_session
from app.main import app
from app.models import QuestProgress
from app.services.quest_catalog import QUESTS,MILESTONES,SPOT_REQUIREMENTS,SPOT_CONDITIONS
from app.services.hunt_planner import HUNT_SPOTS
from test_online import online,headers


def item(data,slug):return next(q for q in data['quests'] if q['slug']==slug)
def put(client,slug,status='in_progress',unlocked=None,char=1,who='alice'):
    return client.put(f'/characters/{char}/quests/{slug}',headers=headers(who),json={'status':status,'unlocked':unlocked or []})


def test_initial_unknown_progress_is_owned_and_never_inferred_from_kills(online):
    assert online.get('/characters/1/quests').status_code==401
    assert online.get('/characters/1/quests',headers=headers('bob')).status_code==404
    online.patch('/characters/1/bestiary/1',headers=headers(),json={'kills':1000})
    data=online.get('/characters/1/quests',headers=headers()).json()
    assert data['summary']['completed']==0 and data['summary']['unlocked']==0
    assert all(q['status']=='unknown' for q in data['quests'])
    assert data['spot_access']['feyrist-meadows-day']['status']=='unknown'
    assert 'not-a-real-spot' not in data['spot_access']


def test_access_is_distinct_from_quest_completion_and_dependencies_remain_manual(online):
    response=put(online,'ice-islands',unlocked=['helheim'])
    assert response.status_code==200
    data=response.json()
    assert item(data,'ice-islands')['status']=='in_progress'
    assert item(data,'barbarian-test')['status']=='unknown'
    assert data['spot_access']['helheim-upper-floors']['status']=='unlocked'
    assert data['spot_access']['formorgar-mines-floor-2']['status']=='pending'
    assert data['summary']['completed']==0
    completed=put(online,'ice-islands','completed').json()
    assert set(item(completed,'ice-islands')['unlocked'])=={'tyrsung','helheim','inukaya','formorgar'}
    assert completed['summary']['completed']==1
    reset=put(online,'ice-islands','unknown').json()
    assert item(reset,'ice-islands')['unlocked']==[] and reset['summary']['completed']==0
    assert put(online,'ice-islands','not_started',['helheim']).status_code==422


def test_deep_banuta_needs_both_recorded_checkpoints(online):
    partial=put(online,'wrath-emperor',unlocked=['deep-banuta']).json()
    assert partial['spot_access']['deeper-banuta']['status']=='unknown'
    full=put(online,'ape-city',unlocked=['banuta']).json()
    assert full['spot_access']['deeper-banuta']['status']=='unlocked'
    assert item(full,'wrath-emperor')['status']=='in_progress'


def test_djinn_factions_cannot_both_be_active(online):
    assert put(online,'djinn-blue','completed').status_code==200
    assert put(online,'djinn-green','in_progress').status_code==409
    assert put(online,'djinn-green','completed').status_code==409
    assert put(online,'djinn-blue','unknown').status_code==200
    assert put(online,'djinn-green','completed').status_code==200
    # Another owner has an independent faction choice.
    assert put(online,'djinn-blue','completed',char=2,who='bob').status_code==200


def test_unknown_or_foreign_checkpoints_and_foreign_characters_are_rejected(online):
    assert put(online,'missing').status_code==404
    assert put(online,'ice-islands',unlocked=['rashid']).status_code==422
    assert put(online,'ice-islands',char=2).status_code==404
    assert put(online,'ice-islands',status='unlocked').status_code==422
    assert online.put('/characters/1/quests/postman',headers=headers(),json={'status':'completed','owner_id':'bob'}).status_code==422


def test_delete_character_removes_checklist_without_affecting_others(online):
    put(online,'postman','completed')
    put(online,'postman','completed',char=2,who='bob')
    assert online.delete('/characters/1',headers=headers()).status_code==200
    with next(app.dependency_overrides[get_session]()) as session:
        rows=session.exec(select(QuestProgress)).all()
        assert len(rows)==1 and rows[0].character_id==2


def test_catalog_only_maps_real_spots_and_known_dependencies():
    spots={s.slug for s in HUNT_SPOTS}
    assert set(SPOT_REQUIREMENTS)|set(SPOT_CONDITIONS)<=spots
    assert len({q['slug'] for q in QUESTS})==len(QUESTS)
    for q in QUESTS:
        assert q['source_url'].startswith('https://') and q['reviewed_at']
        assert set(q['dependencies'])<=set(MILESTONES)
        assert len({m['slug'] for m in q['milestones']})==len(q['milestones'])


def test_tyrsung_also_requires_the_ice_islands_stage(online):
    partial=put(online,'barbarian-test','completed').json()
    assert partial['spot_access']['tyrsung-jotunar']['status']=='unknown'
    full=put(online,'ice-islands',unlocked=['tyrsung']).json()
    assert full['spot_access']['tyrsung-jotunar']['status']=='unlocked'


def test_dream_courts_portals_do_not_unlock_labyrinth_or_other_stages(online):
    data=put(online,'dream-courts',unlocked=['courts']).json()
    assert item(data,'dream-courts')['status']=='in_progress'
    assert data['spot_access']['dream-courts-summer']['status']=='pending'
    assert data['spot_access']['buried-cathedral-spectres']['status']=='pending'
    assert data['boss_access']['faceless bane']['status']=='pending'
    data=put(online,'dream-courts',unlocked=['courts','labyrinth']).json()
    assert data['spot_access']['dream-courts-summer']['status']=='unknown'
    data=put(online,'threatened-dreams',unlocked=['feyrist']).json()
    assert data['spot_access']['dream-courts-summer']['status']=='unlocked'
    assert data['spot_access']['dream-courts-winter']['status']=='unknown'
    assert item(data,'threatened-dreams')['status']=='in_progress'


def test_drume_requires_completed_investigations_not_just_boss_rooms(online):
    put(online,'order-lion',unlocked=['drume'])
    put(online,'order-falcon',unlocked=['oberon'])
    data=put(online,'order-cobra',unlocked=['scarlett']).json()
    assert data['boss_access']['grand master oberon']['status']=='unlocked'
    assert data['boss_access']['scarlett etzel']['status']=='unlocked'
    assert data['boss_access']['drume']['status']=='pending'
    put(online,'order-falcon',unlocked=['oberon','investigation'])
    data=put(online,'order-cobra',unlocked=['scarlett','investigation']).json()
    assert data['boss_access']['drume']['status']=='unlocked'
    assert item(data,'order-cobra')['status']=='in_progress'
    assert item(data,'order-falcon')['status']=='in_progress'
    assert data['summary']['completed']==0
    data=put(online,'order-cobra','not_started').json()
    assert data['boss_access']['drume']['status']=='pending'


def test_goroma_boat_and_barrier_are_independent(online):
    data=put(online,'shattered-isles',unlocked=['goroma']).json()
    assert data['spot_access']['goroma-pirates-sea-captain']['status']=='unlocked'
    assert data['spot_access']['goroma-cults']['status']=='pending'
    assert data['spot_access']['laguna-islands-tortoises']['status']=='pending'
    data=put(online,'shattered-isles',unlocked=['goroma','meriana','volcano']).json()
    assert data['spot_access']['goroma-cults']['status']=='unlocked'
    assert data['spot_access']['goroma-hellgorge-fire-devils']['status']=='unlocked'
    assert data['spot_access']['nargor-undead-cave-ghosts']['status']=='pending'
    assert data['summary']['completed']==0


def test_exotic_access_does_not_imply_wreckoning_or_bosses(online):
    data=put(online,'pirates-tail',unlocked=['rascacoon']).json()
    assert data['spot_access']['exotic-cave']['status']=='unlocked'
    assert data['spot_access']['rascacoon-pirat-mine']['status']=='unlocked'
    assert data['spot_access']['the-wreckoning-pirats']['status']=='pending'
    assert data['boss_access']["tentugly's head"]['status']=='pending'
    assert data['boss_access']['ratmiral blackwhiskers']['status']=='pending'
    data=put(online,'pirates-tail',unlocked=['rascacoon','tentugly']).json()
    assert data['boss_access']["tentugly's head"]['status']=='unlocked'
    assert data['boss_access']['ratmiral blackwhiskers']['status']=='pending'
    data=put(online,'pirates-tail',unlocked=['rascacoon','tentugly','wreckoning']).json()
    assert data['spot_access']['the-wreckoning-pirats']['status']=='unlocked'
    assert data['boss_access']['ratmiral blackwhiskers']['status']=='unlocked'
    assert data['summary']['completed']==0


def test_yalahar_city_access_does_not_require_final_quest_or_optional_boats(online):
    data=put(online,'way-yalahar',unlocked=['city']).json()
    assert data['spot_access']['yalahar-pirates']['status']=='unlocked'
    assert item(data,'way-yalahar')['status']=='in_progress'
    assert item(data,'way-yalahar')['unlocked']==['city']
    assert item(data,'way-yalahar')['required_level']==0
    assert item(data,'yalahar-searoutes')['status']=='unknown'
    assert data['spot_access']['yalahar-factory-golems']['status']=='unlocked'
    assert [r['key'] for r in data['spot_access']['yalahar-factory-golems']['requirements']]==['way-yalahar:city']
    data=put(online,'way-yalahar','completed').json()
    assert item(data,'yalahar-searoutes')['unlocked']==[]


def test_cult_hunt_entries_do_not_unlock_their_bosses_or_other_cults(online):
    data=put(online,'cults-tibia',unlocked=['minotaurs']).json()
    assert data['spot_access']['mintwallin-minotaur-cults']['status']=='unlocked'
    assert data['boss_access']['the false god']['status']=='pending'
    assert data['spot_access']['carlin-cults-of-tibia']['status']=='pending'
    assert item(data,'threatened-dreams')['status']=='unknown'
    data=put(online,'cults-tibia',unlocked=['minotaurs','false-god']).json()
    assert data['boss_access']['the false god']['status']=='unlocked'
    assert data['summary']['completed']==0


def test_forgotten_portals_and_boss_routes_are_separate(online):
    data=put(online,'forgotten-knowledge',unlocked=['energy','death','holy']).json()
    for slug in ('cosmic-chamber-servant-replicas','old-masonry-shapers','astral-shaper-dungeon'):
        assert data['spot_access'][slug]['status']=='unlocked'
    assert data['boss_access']['lloyd']['status']=='pending'
    assert data['boss_access']['lady tenebris']['status']=='pending'
    # Earth Portal is an optional shortcut, not a mandatory gate on the walking route.
    assert 'desecrated-glade-orclops' not in data['spot_access']
    data=put(online,'forgotten-knowledge',unlocked=['energy','death','tenebris']).json()
    assert data['boss_access']['lady tenebris']['status']=='unlocked'
    assert data['boss_access']['lloyd']['status']=='pending'
    assert data['summary']['completed']==0


def test_heart_hub_requires_all_three_routes_and_does_not_gate_regular_hunt(online):
    data=put(online,'heart-destruction',unlocked=['ankrahmun']).json()
    assert data['boss_access']['anomaly']['status']=='unlocked'
    assert data['boss_access']['rupture']['status']=='pending'
    assert data['boss_access']['eradicator']['status']=='pending'
    data=put(online,'heart-destruction',unlocked=['ankrahmun','zao','svargrond','hub']).json()
    assert data['boss_access']['eradicator']['status']=='unlocked'
    assert data['boss_access']['outburst']['status']=='unlocked'
    assert 'otherworld-main-regular-creatures' not in data['spot_access']
    assert 'world devourer' not in data['boss_access']  # charges are not permanent access
    assert data['summary']['completed']==0


def test_rathleton_ranks_do_not_promise_a_rotation_or_gate_oramond_west(online):
    data=put(online,'rathleton',unlocked=['commoner']).json()
    for slug in ('rathleton-catacombs-wrath','rathleton-catacombs-golems','rathleton-catacombs-minotaurs'):
        assert data['spot_access'][slug]['status']=='unlocked'
    assert data['spot_access']['oramond-glooth-bandits']['status']=='pending'
    assert data['spot_access']['lower-glooth-factory-south-war-golems']['status']=='pending'
    assert 'oramond-west' not in data['spot_access']
    assert 'votação' in item(data,'rathleton')['notes']
    data=put(online,'rathleton',unlocked=['commoner','citizen']).json()
    assert data['spot_access']['oramond-glooth-bandits']['status']=='unlocked'
    assert data['spot_access']['lower-glooth-factory-south-war-golems']['status']=='unlocked'
    assert data['summary']['completed']==0


def test_grimvale_shortcut_does_not_replace_boss_or_island_access(online):
    data=put(online,'grimvale',unlocked=['shortcut']).json()
    assert data['boss_access']['black vixen']['status']=='pending'
    assert 'edron-lycanthrope-grounds' not in data['spot_access']
    assert 'cormaya-lycanthrope-grounds' not in data['spot_access']
    assert data['spot_access']['darashia-lion-sanctum']['status']=='pending'
    assert data['spot_access']['oskayaat-murky-caverns']['status']=='pending'
    assert data['spot_access']['oskayaat-undercity-weretigers']['status']=='pending'
    data=put(online,'grimvale',unlocked=['leaders','oskayaat']).json()
    for name in ('black vixen','bloodback','darkfang','sharpclaw','shadowpelt'):
        assert data['boss_access'][name]['status']=='unlocked'
    assert data['spot_access']['oskayaat-murky-caverns']['status']=='unlocked'
    assert 'mosaics' not in item(data,'grimvale')['unlocked']
    assert data['summary']['completed']==0


def test_explorer_novice_does_not_infer_expeditions_or_bridges(online):
    data=put(online,'explorer-society',unlocked=['novice']).json()
    assert item(data,'explorer-society')['unlocked']==['novice']
    assert item(data,'way-yalahar')['status']=='unknown'
    assert item(data,'ice-islands')['status']=='unknown'
    assert data['summary']['completed']==0


def test_zao_stages_keep_muggy_plains_and_revolution_distinct(online):
    data=put(online,'new-frontier',unlocked=['zao']).json()
    assert item(data,'new-frontier')['unlocked']==['zao']
    assert item(data,'children-revolution')['status']=='unknown'
    data=put(online,'new-frontier','completed').json()
    assert 'muggy-plains' in item(data,'new-frontier')['unlocked']
    assert item(data,'children-revolution')['status']=='unknown'
    data=put(online,'children-revolution','completed').json()
    assert set(item(data,'children-revolution')['unlocked'])=={'tactical-map','corruption','weapons','poison','symbols','phantom-army'}
    assert item(data,'wrath-emperor')['status']=='unknown'
    data=put(online,'wrath-emperor',unlocked=['zzupplies']).json()
    assert data['spot_access']['deeper-banuta']['status']=='pending'
    assert data['spot_access']['zao-lizard-city']['status']=='pending'


def test_krailos_depot_is_not_a_hunt_requirement(online):
    data=put(online,'krailos-hungry',unlocked=['depot']).json()
    for slug in ('krailos-nightmares','krailos-steppe','krailos-spider-lair'):
        assert slug not in data['spot_access']
    assert item(data,'krailos-hungry')['status']=='in_progress'
    assert data['summary']['completed']==0


def test_kilmaresh_boats_do_not_unlock_wanted_and_sister_needs_masks(online):
    data=put(online,'kilmaresh',unlocked=['boats']).json()
    assert data['boss_access']['neferi the spy']['status']=='pending'
    for slug in ('issavi-nykri-delta','kilmaresh-central-steppe','kilmaresh-southern-steppe','kilmaresh-green-belt'):
        assert slug not in data['spot_access']
    data=put(online,'kilmaresh',unlocked=['wanted']).json()
    assert data['boss_access']['neferi the spy']['status']=='unlocked'
    assert data['boss_access']['amenef the burning']['status']=='unlocked'
    assert data['boss_access']['sister hetai']['status']=='pending'
    data=put(online,'kilmaresh',unlocked=['wanted','masks']).json()
    assert data['boss_access']['sister hetai']['status']=='unlocked'
    assert 'boats' not in item(data,'kilmaresh')['unlocked']
    assert data['summary']['completed']==0


def test_iksupan_entry_unlocks_ahau_but_not_the_second_part(online):
    data=put(online,'galthen-city-gold',unlocked=['iksupan']).json()
    assert data['spot_access']['iksupan']['status']=='unlocked'
    assert data['boss_access']['ahau']['status']=='unlocked'
    assert data['boss_access']['mitmah vanguard']['status']=='pending'
    assert item(data,'order-lion')['status']=='unknown'
    data=put(online,'galthen-city-gold',unlocked=['iksupan','sacred-waters','mitmah']).json()
    assert data['boss_access']['mitmah vanguard']['status']=='unlocked'
    assert data['summary']['completed']==0


def test_marapur_travel_does_not_unlock_timiras_later_access(online):
    data=put(online,'within-tides',unlocked=['marapur']).json()
    assert data['boss_access']['timira the many-headed']['status']=='pending'
    data=put(online,'within-tides',unlocked=['marapur','timira']).json()
    assert data['boss_access']['timira the many-headed']['status']=='unlocked'
    assert item(data,'within-tides')['status']=='in_progress'
    assert data['summary']['completed']==0


def test_iksupan_regular_hunt_excludes_ritual_only_cursed_apes():
    spot=next(s for s in HUNT_SPOTS if s.slug=='iksupan')
    assert 'Cursed Ape' not in {c.name for c in spot.creatures}
    assert 'ritual' in spot.access_notes


def test_inquisition_wings_and_blessings_remain_separate(online):
    data=put(online,'inquisition',unlocked=['forge']).json()
    assert data['boss_access']['ushuriel']['status']=='unlocked'
    assert data['boss_access']['zugurosh']['status']=='pending'
    assert data['boss_access']['hellgorak']['status']=='pending'
    assert 'blessings' not in item(data,'inquisition')['unlocked']
    data=put(online,'inquisition',unlocked=['forge','crystal']).json()
    assert data['boss_access']['zugurosh']['status']=='unlocked'
    assert data['boss_access']['madareth']['status']=='pending'
    assert 'ungreez' not in data['boss_access']
    assert 'lower-roshamuul-surface' not in data['spot_access']
    assert data['summary']['completed']==0


def test_ferumbras_seal_routes_do_not_imply_godbreaker_delivery(online):
    seals=['plagirath','zamulosh','mazoran','razzagorn','ragiaz','tarbaz','shulgrax']
    data=put(online,'ferumbras-ascension',unlocked=['entry']).json()
    assert data['boss_access']['plagirath']['status']=='pending'
    data=put(online,'ferumbras-ascension',unlocked=['entry',*seals,'ascension']).json()
    for name in seals:
        assert data['boss_access'][name]['status']=='unlocked'
    assert data['boss_access']['ferumbras mortal shell']['status']=='pending'
    assert 'godbreaker' not in item(data,'ferumbras-ascension')['unlocked']
    data=put(online,'ferumbras-ascension',unlocked=['entry',*seals,'godbreaker','ascension']).json()
    assert data['boss_access']['ferumbras mortal shell']['status']=='unlocked'
    assert data['summary']['completed']==0


def test_ferumbras_raid_is_not_mortal_shell(online):
    data=put(online,'ferumbras-ascension','completed').json()
    assert data['boss_access']['ferumbras mortal shell']['status']=='unlocked'
    assert 'ferumbras' not in data['boss_access']


def test_forgotten_all_portals_do_not_unlock_all_bosses_or_final_fight(online):
    portals=['energy','death','holy','earth','ice','fire']
    data=put(online,'forgotten-knowledge',unlocked=portals).json()
    for name in ('melting frozen horror','the enraged thorn knight','soul of dragonking zyrtarch','the time guardian','the last lore keeper'):
        assert data['boss_access'][name]['status']=='pending'
    assert data['summary']['completed']==0


def test_forgotten_boss_routes_check_the_correct_portal_and_optional_earth(online):
    data=put(online,'forgotten-knowledge',unlocked=['thorn','frozen','zyrtarch','time']).json()
    assert data['boss_access']['the enraged thorn knight']['status']=='unlocked'
    assert data['boss_access']['melting frozen horror']['status']=='pending'
    assert data['boss_access']['soul of dragonking zyrtarch']['status']=='pending'
    assert data['boss_access']['the time guardian']['status']=='pending'
    data=put(online,'forgotten-knowledge',unlocked=['thorn','frozen','zyrtarch','time','ice','fire','holy']).json()
    for name in ('melting frozen horror','the enraged thorn knight','soul of dragonking zyrtarch','the time guardian'):
        assert data['boss_access'][name]['status']=='unlocked'
    assert 'earth' not in item(data,'forgotten-knowledge')['unlocked']


def test_forgotten_final_needs_confirmed_wins_not_only_boss_routes(online):
    routes=['energy','death','holy','earth','ice','fire','tenebris','lloyd','frozen','thorn','zyrtarch','time']
    data=put(online,'forgotten-knowledge',unlocked=routes).json()
    assert data['boss_access']['the last lore keeper']['status']=='pending'
    data=put(online,'forgotten-knowledge',unlocked=[*routes,'lore-keeper']).json()
    assert data['boss_access']['the last lore keeper']['status']=='unlocked'
    assert data['summary']['completed']==0


def test_forgotten_existing_records_remain_compatible_with_expanded_catalog(online):
    # Simulate a saved record from the original six-checkpoint catalog.
    old=['energy','death','holy','earth','tenebris','lloyd']
    import json
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(QuestProgress(character_id=1,quest_slug='forgotten-knowledge',status='in_progress',unlocked_json=json.dumps(old)))
        session.commit()
    data=online.get('/characters/1/quests',headers=headers()).json()
    assert set(item(data,'forgotten-knowledge')['unlocked'])==set(old)
    assert data['boss_access']['the last lore keeper']['status']=='pending'
    with next(app.dependency_overrides[get_session]()) as session:
        record=session.get(QuestProgress,(1,'forgotten-knowledge'));record.status='completed';session.add(record);session.commit()
    data=online.get('/characters/1/quests',headers=headers()).json()
    assert len(item(data,'forgotten-knowledge')['unlocked'])==13
    assert data['boss_access']['the last lore keeper']['status']=='unlocked'


def test_cult_regular_hunts_do_not_confirm_trials_or_six_boss_wins(online):
    grounds=['humans','barkless','misguided','minotaurs','life']
    data=put(online,'cults-tibia',unlocked=grounds).json()
    for name in ('ravenous hunger','the souldespoiler','the sandking','essence of malice','the source of corruption'):
        assert data['boss_access'][name]['status']=='pending'
    assert item(data,'threatened-dreams')['status']=='unknown'
    assert data['summary']['completed']==0


def test_cult_bosses_use_their_own_trial_and_ground(online):
    data=put(online,'cults-tibia',unlocked=['hunger','souldespoiler','sandking','malice','voidborn']).json()
    assert data['boss_access']['the unarmored voidborn']['status']=='unlocked'
    for name in ('ravenous hunger','the souldespoiler','the sandking','essence of malice'):
        assert data['boss_access'][name]['status']=='pending'
    data=put(online,'cults-tibia',unlocked=['hunger','barkless','souldespoiler','misguided','sandking','life','malice','humans']).json()
    for name in ('ravenous hunger','the souldespoiler','the sandking','essence of malice'):
        assert data['boss_access'][name]['status']=='unlocked'
    assert data['boss_access']['the source of corruption']['status']=='pending'


def test_cult_final_distinguishes_boss_access_arts_and_reported_wins(online):
    routes=['humans','barkless','misguided','minotaurs','life','false-god','hunger','souldespoiler','voidborn','sandking','malice']
    data=put(online,'cults-tibia',unlocked=[*routes,'arts']).json()
    assert data['boss_access']['the source of corruption']['status']=='pending'
    data=put(online,'cults-tibia',unlocked=[*routes,'source']).json()
    assert data['boss_access']['the source of corruption']['status']=='pending'
    data=put(online,'cults-tibia',unlocked=[*routes,'arts','source']).json()
    assert data['boss_access']['the source of corruption']['status']=='unlocked'
    assert data['summary']['completed']==0


def test_cult_old_progress_stays_partial_and_completed_quest_covers_expansion(online):
    old=['humans','barkless','misguided','minotaurs','life','false-god']
    data=put(online,'cults-tibia',unlocked=old).json()
    assert set(item(data,'cults-tibia')['unlocked'])==set(old)
    assert data['boss_access']['the source of corruption']['status']=='pending'
    data=put(online,'cults-tibia','completed').json()
    assert len(item(data,'cults-tibia')['unlocked'])==13
    assert data['boss_access']['the source of corruption']['status']=='unlocked'


def test_dream_labyrinth_does_not_imply_seven_keys_or_arena_access(online):
    data=put(online,'dream-courts',unlocked=['courts','labyrinth']).json()
    for name in ('plagueroot','malofur mangrinder','maxxenius','alptramun','izcandar the banished','the nightmare beast'):
        assert data['boss_access'][name]['status']=='pending'
    assert data['summary']['completed']==0


def test_dream_arena_route_does_not_imply_five_victories(online):
    route=['labyrinth','seven-keys','arena']
    data=put(online,'dream-courts',unlocked=route).json()
    for name in ('plagueroot','malofur mangrinder','maxxenius','alptramun','izcandar the banished'):
        assert data['boss_access'][name]['status']=='unlocked'
    assert data['boss_access']['the nightmare beast']['status']=='pending'
    # Wins may repeat a boss; final permission needs no five-distinct-boss flags.
    data=put(online,'dream-courts',unlocked=[*route,'nightmare']).json()
    assert data['boss_access']['the nightmare beast']['status']=='unlocked'
    assert data['summary']['completed']==0


def test_dream_previous_accesses_are_preserved_in_expanded_catalog(online):
    old=['courts','carnivors','cellar','cathedral','faceless','labyrinth']
    data=put(online,'dream-courts',unlocked=old).json()
    assert set(item(data,'dream-courts')['unlocked'])==set(old)
    assert data['boss_access']['the nightmare beast']['status']=='pending'
    data=put(online,'dream-courts','completed').json()
    assert len(item(data,'dream-courts')['unlocked'])==9
    assert data['boss_access']['the nightmare beast']['status']=='unlocked'


def test_new_accesses_keep_independent_paths_and_saved_progress(online):
    data=put(online,'white-raven',unlocked=['catacombs']).json()
    assert data['spot_access']['isle-of-the-kings-catacombs']['status']=='pending'
    data=put(online,'white-raven',unlocked=['catacombs','passage']).json()
    assert data['spot_access']['isle-of-the-kings-catacombs']['status']=='unlocked'
    data=put(online,'beregar',unlocked=['royal-route']).json()
    assert data['spot_access']['beregar-furious-trolls']['status']=='pending'
    assert 'fenrock-dragon-lords' not in data['spot_access']
    data=put(online,'beregar',unlocked=['royal-route','city','going-down']).json()
    assert data['spot_access']['beregar-furious-trolls']['status']=='unlocked'
    assert item(data,'beregar')['status']=='in_progress'
    assert 'rescue' not in item(data,'beregar')['unlocked']
    data=put(online,'bigfoots-burden',unlocked=['warzone-1']).json()
    assert data['spot_access']['gnomegate-crystal-grounds']['status']=='pending'
    assert item(data,'bigfoots-burden')['unlocked']==['warzone-1']


def test_world_conditions_never_turn_into_permanent_access(online):
    data=put(online,'liquid-black',unlocked=['visitor']).json()
    assert data['spot_access']['deepling-temple-complex']['status']=='unlocked'
    assert data['spot_access']['drowned-library']['status']=='conditional'
    assert data['boss_access']['jaul']['status']=='pending'
    data=put(online,'liquid-black','completed').json()
    for name in ('jaul','obujos','tanjis'):
        assert data['boss_access'][name]['status']=='conditional'
        assert data['boss_access'][name]['conditions']
    data=put(online,'grimvale','completed').json()
    assert data['boss_access']['feroxa']['status']=='conditional'
    data=put(online,'dangerous-depths','completed').json()
    assert data['spot_access']['warzone-4']['status']=='conditional'
    assert data['boss_access']['the baron from below']['status']=='conditional'
    assert data['spot_access']['gnome-deep-hub-ravenous-lava-lurkers']['status']=='unlocked'
    data=put(online,'liquid-black','unknown').json()
    assert data['spot_access']['drowned-library']['status']=='unknown'
    assert data['spot_access']['drowned-library']['conditions']


def test_library_and_grave_final_access_require_explicit_progress(online):
    data=put(online,'secret-library',unlocked=['library','final']).json()
    assert data['boss_access']['the scourge of oblivion']['status']!='unlocked'
    data=put(online,'secret-library','completed').json()
    assert data['boss_access']['lokathmor']['status']=='unknown'
    data=put(online,'order-falcon',unlocked=['investigation']).json()
    assert data['boss_access']['the scourge of oblivion']['status']=='unlocked'
    assert item(data,'lost-brother')['status']=='unknown'
    data=put(online,'grave-danger',unlocked=['start','zelos']).json()
    assert data['boss_access']['king zelos']['status']=='pending'
    assert item(data,'order-cobra')['status']=='unknown'
    data=put(online,'grave-danger',unlocked=['start','zelos','graves']).json()
    assert data['boss_access']['king zelos']['status']=='unlocked'
    assert data['boss_access']['scarlett etzel']['status']=='unknown'


def test_poi_and_lion_guardians_do_not_imply_boss_availability_or_victories(online):
    data=put(online,'pits-inferno',unlocked=['shortcut']).json()
    assert data['boss_access']['dracola']['status']=='pending'
    assert 'first-spirit' not in item(data,'pits-inferno')['unlocked']
    data=put(online,'pits-inferno',unlocked=['ashfalor']).json()
    assert data['boss_access']['dracola']['status']=='conditional'
    data=put(online,'grimvale',unlocked=['lion-ring']).json()
    assert data['boss_access']['katex blood tongue']['status']=='pending'
    data=put(online,'grimvale',unlocked=['lion-ring','lion-beasts']).json()
    assert data['boss_access']['katex blood tongue']['status']=='unlocked'
    assert item(data,'grimvale')['status']=='in_progress'


def test_seacrest_west_uses_first_mission_and_preserves_world_condition(online):
    data=put(online,'twenty-miles',unlocked=['west']).json()
    access=data['spot_access']['seacrest-grounds-west-serpents']
    assert access['status']=='conditional' and access['conditions']
    assert {r['key'] for r in access['requirements']}=={'twenty-miles:west'}
    assert item(data,'twenty-miles')['unlocked']==['west']
    assert item(data,'twenty-miles')['status']=='in_progress'
    data=put(online,'twenty-miles','completed').json()
    assert data['spot_access']['seacrest-grounds-west-serpents']['status']=='conditional'
    assert len(item(data,'twenty-miles')['unlocked'])==3
    data=put(online,'twenty-miles','unknown').json()
    assert data['spot_access']['seacrest-grounds-west-serpents']['status']=='unknown'


def test_djinn_hunt_access_does_not_require_trade_or_repeatable_task(online):
    data=put(online,'djinn-blue',unlocked=['enemy-tower']).json()
    assert data['spot_access']['malouquah-green-djinns']['status']=='unlocked'
    assert item(data,'djinn-blue')['unlocked']==['enemy-tower']
    assert data['spot_access']['yalahar-efreet-territory']['status']!='unlocked'
    assert put(online,'djinn-green',unlocked=['enemy-tower']).status_code==409
    data=put(online,'djinn-blue',unlocked=['enemy-tower','yalahar']).json()
    assert data['spot_access']['yalahar-efreet-territory']['status']=='unknown'
    data=put(online,'way-yalahar',unlocked=['city']).json()
    assert data['spot_access']['yalahar-efreet-territory']['status']=='unlocked'
    put(online,'djinn-blue','unknown')
    data=put(online,'djinn-green',unlocked=['enemy-tower']).json()
    assert data['spot_access']['ashtadaramai-blue-djinns']['status']=='unlocked'
    assert 'trade' not in item(data,'djinn-green')['unlocked']
    data=put(online,'djinn-green','completed').json()
    assert data['spot_access']['yalahar-blue-djinns']['status']=='unlocked'
    assert item(data,'djinn-blue')['status']=='unknown'
    assert 'edron-forgotten-tomb-blue-djinns' not in data['spot_access']


def test_muggy_and_lightbearer_preserve_regional_and_event_requirements(online):
    data=put(online,'new-frontier',unlocked=['muggy-plains']).json()
    for slug in ('muggy-plains-rice-fields-caimans','muggy-plains-stampor-cave'):
        assert data['spot_access'][slug]['status']=='unlocked'
    assert 'zao' not in item(data,'new-frontier')['unlocked']
    data=put(online,'ape-city',unlocked=['forbidden']).json()
    assert data['spot_access']['forbidden-lands-tiquanda']['status']=='unlocked'
    assert data['spot_access']['lightbearer-forbidden-lands']['status']=='conditional'
    data=put(online,'shattered-isles',unlocked=['ramoa']).json()
    assert data['spot_access']['lightbearer-ramoa']['status']=='pending'
    data=put(online,'shattered-isles',unlocked=['meriana','goroma','volcano','ramoa']).json()
    assert data['spot_access']['lightbearer-ramoa']['status']=='conditional'


def test_yalahar_shortcuts_do_not_block_walking_hunts_or_infer_battle(online):
    data=put(online,'service-yalahar',unlocked=['factory-gate']).json()
    assert data['spot_access']['yalahar-factory-war-golems']['status']=='unknown'
    assert item(data,'service-yalahar')['unlocked']==['factory-gate']
    assert item(data,'way-yalahar')['status']=='unknown'
    data=put(online,'way-yalahar',unlocked=['city']).json()
    for slug in ('yalahar-factory-golems','yalahar-alchemist-blobs','yalahar-sunken-quarter'):
        assert data['spot_access'][slug]['status']=='unlocked'
        assert [r['key'] for r in data['spot_access'][slug]['requirements']]==['way-yalahar:city']
    assert 'battle' not in item(data,'service-yalahar')['unlocked']
    assert item(data,'yalahar-searoutes')['status']=='unknown'
    data=put(online,'service-yalahar','completed').json()
    assert len(item(data,'service-yalahar')['unlocked'])==9
    assert item(data,'yalahar-searoutes')['status']=='unknown'


def test_beginner_quest_stages_do_not_gate_regular_hunts_or_infer_progress(online):
    data=put(online,'sea-light',unlocked=['rare-crystal']).json()
    assert item(data,'sea-light')['unlocked']==['rare-crystal']
    assert 'edron-lost-mines-undead-workers' not in data['spot_access']
    assert 'the collector' not in data['boss_access']
    data=put(online,'ravenous-madness',unlocked=['mission']).json()
    assert item(data,'ravenous-madness')['unlocked']==['mission']
    assert 'thais-rabid-wolf-den' not in data['spot_access']
    assert 'trollwut' not in data['boss_access']
    assert put(online,'ravenous-madness',unlocked=['rare-crystal']).status_code==422
    data=put(online,'ravenous-madness','completed').json()
    assert len(item(data,'ravenous-madness')['unlocked'])==3
    assert item(data,'sea-light')['status']=='in_progress'


def test_world_only_spots_are_conditional_without_inventing_personal_quests(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    for slug in ('nomads-blue-shadow-tomb-camp','nomads-blue-tarpit-tomb-camp','nomads-blue-ancient-ruins-camp','lightbearer-dwacatra','lightbearer-drefia'):
        access=data['spot_access'][slug]
        assert access['status']=='conditional'
        assert access['requirements']==[] and access['conditions']
    assert data['summary']['unlocked']==0
    data=put(online,'travelling-trader','completed').json()
    assert data['spot_access']['nomads-blue-shadow-tomb-camp']['status']=='conditional'
    assert len(data['spot_access']['lightbearer-dwacatra']['conditions'])==2
    assert 'quirefang-hatchery-brawlers' not in data['spot_access']


def test_initial_weretiger_hunt_does_not_require_later_fog_portal(online):
    data=put(online,'grimvale',unlocked=['mosaics']).json()
    assert data['spot_access']['oskayaat-undercity-weretigers']['status']=='pending'
    data=put(online,'grimvale',unlocked=['oskayaat']).json()
    access=data['spot_access']['oskayaat-undercity-weretigers']
    assert access['status']=='unlocked'
    assert [r['key'] for r in access['requirements']]==['grimvale:oskayaat']
    assert item(data,'grimvale')['unlocked']==['oskayaat']
    assert data['spot_access']['lightbearer-magician-quarter']['status']=='unknown'
    data=put(online,'way-yalahar',unlocked=['city']).json()
    assert data['spot_access']['lightbearer-magician-quarter']['status']=='conditional'


def test_mage_tower_route_never_implies_portal_or_consumable_boss_eligibility(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    assert data['spot_access']['another-dimension-yielothax']['status']=='unknown'
    data=put(online,'new-frontier',unlocked=['zao']).json()
    assert data['spot_access']['another-dimension-yielothax']['status']=='pending'
    assert item(data,'new-frontier')['unlocked']==['zao']
    data=put(online,'new-frontier',unlocked=['mage-tower']).json()
    for access in (data['spot_access']['another-dimension-yielothax'],data['boss_access']['raging mage']):
        assert access['status']=='conditional' and access['conditions']
        assert [r['key'] for r in access['requirements']]==['new-frontier:mage-tower']
    assert item(data,'new-frontier')['status']=='in_progress'
    data=put(online,'new-frontier','completed').json()
    assert data['boss_access']['raging mage']['status']=='conditional'
    data=put(online,'new-frontier','unknown').json()
    assert data['spot_access']['another-dimension-yielothax']['status']=='unknown'


def test_horses_lake_and_fury_availability_does_not_require_a_quest_record(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    for slug in ('thais-horse-station-loose-horses','lake-equivocolao-dirty-bog-frogs','lake-equivocolao-clean-filth-toads','fury-hell-gates'):
        access=data['spot_access'][slug]
        assert access['status']=='conditional' and access['requirements']==[]
        assert access['conditions']
    assert data['spot_access']['lake-equivocolao-dirty-bog-frogs']['conditions']!=data['spot_access']['lake-equivocolao-clean-filth-toads']['conditions']
    assert data['boss_access']['furyosa']['status']=='conditional'
    assert data['boss_access']['furyosa']['requirements']==[]
    assert data['summary']['completed']==0 and data['summary']['unlocked']==0
    data=put(online,'postman','completed').json()
    assert data['spot_access']['fury-hell-gates']['status']=='conditional'
    assert data['boss_access']['furyosa']['status']=='conditional'


def test_world_hunt_coverage_never_adds_personal_progress(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    world_spots=[s.slug for s in HUNT_SPOTS if any(tag in s.tags for tag in ('world change','event'))]
    assert set(world_spots)<=SPOT_CONDITIONS.keys()
    for slug in ('hive-main-structure','poacher-lair','nightmare-isles-bestiary','chyllfroest-lost-world-deep','greenshore-insectoid-invasion','edron-demonwar-crypt','femor-hills-woodland-bestiary'):
        access=data['spot_access'][slug]
        assert access['status']=='conditional' and access['requirements']==[]
        assert access['conditions']
    assert data['summary']['unlocked']==0 and data['summary']['completed']==0
    assert len(data['spot_access']['hive-main-structure']['conditions'])==2
    data=put(online,'new-frontier','completed').json()
    assert data['spot_access']['hive-main-structure']['status']=='conditional'
    assert data['spot_access']['chyllfroest-lost-world-deep']['status']=='conditional'


def test_horestis_jar_chances_are_not_a_permanent_quest_flag(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    for slug in ('ankrahmun-desert-honour-guards','horestis-tomb-squidgy-slimes','horestis-tomb-curse-active'):
        assert data['spot_access'][slug]['status']=='conditional'
        assert data['spot_access'][slug]['requirements']==[]
    access=data['boss_access']['horestis']
    assert access['status']=='conditional' and access['requirements']==[]
    assert len(access['conditions'])==2
    assert 'horestis' not in {q['slug'] for q in data['quests']}
    data=put(online,'pits-inferno','completed').json()
    assert data['boss_access']['horestis']['status']=='conditional'
    assert data['spot_access']['horestis-tomb-squidgy-slimes']['conditions']!=data['spot_access']['horestis-tomb-curse-active']['conditions']


def test_feyrist_entry_does_not_unlock_candia_or_later_bosses(online):
    data=put(online,'threatened-dreams',unlocked=['feyrist']).json()
    q=item(data,'threatened-dreams')
    assert q['unlocked']==['feyrist'] and q['status']=='in_progress'
    assert len(q['milestones'])==15
    assert {'candia','dream-true','cherry','family-feud'}<={m['slug'] for m in q['milestones']}
    assert data['spot_access']['feyrist-meadows-day']['status']=='unlocked'
    assert data['boss_access']['kroazur']['status']=='pending'
    assert data['boss_access']['sugar daddy']['status']=='pending'
    data=put(online,'threatened-dreams',unlocked=['feyrist','kroazur']).json()
    assert data['boss_access']['kroazur']['status']=='unlocked'
    assert 'candia' not in item(data,'threatened-dreams')['unlocked']
    data=put(online,'threatened-dreams',unlocked=['feyrist','candia','sugar-daddy']).json()
    assert data['boss_access']['sugar daddy']['status']=='pending'
    data=put(online,'threatened-dreams',unlocked=['feyrist','dream-true','candia','sugar-daddy']).json()
    assert data['boss_access']['sugar daddy']['status']=='unlocked'
    assert 'chocolate-mines' not in item(data,'threatened-dreams')['unlocked']
    assert 'the flaming orchid' not in data['boss_access']
    assert 'gorga' not in data['boss_access']
    assert data['boss_access']['katex blood tongue']['status']=='unknown'


def test_legacy_completed_feyrist_keeps_saved_entry_without_inventing_candia(online):
    import json
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(QuestProgress(character_id=1,quest_slug='threatened-dreams',status='completed',unlocked_json=json.dumps(['feyrist'])))
        session.commit()
    data=online.get('/characters/1/quests',headers=headers()).json()
    q=item(data,'threatened-dreams')
    assert q['status']=='in_progress' and q['unlocked']==['feyrist']
    assert data['summary']['completed']==0
    assert data['spot_access']['feyrist-meadows-day']['status']=='unlocked'
    assert data['boss_access']['sugar daddy']['status']=='pending'
    # An explicit new completion stores and confirms every reviewed stage.
    data=put(online,'threatened-dreams','completed').json()
    assert item(data,'threatened-dreams')['status']=='completed'
    assert len(item(data,'threatened-dreams')['unlocked'])==15
    data=online.get('/characters/1/quests',headers=headers()).json()
    assert item(data,'threatened-dreams')['status']=='completed'
    assert data['boss_access']['sugar daddy']['status']=='unlocked'
    assert item(data,'grimvale')['status']=='unknown'


def test_candia_regular_hunts_use_island_access_not_final_missions(online):
    data=put(online,'threatened-dreams',unlocked=['feyrist']).json()
    for slug in ('candia-chocolate-mines','candia-dessert-dungeons'):
        assert data['spot_access'][slug]['status']=='pending'
    data=put(online,'threatened-dreams',unlocked=['feyrist','candia']).json()
    for slug in ('candia-chocolate-mines','candia-dessert-dungeons'):
        assert data['spot_access'][slug]['status']=='unlocked'
        assert {r['key'] for r in data['spot_access'][slug]['requirements']}=={'threatened-dreams:feyrist','threatened-dreams:candia'}
    assert data['boss_access']['sugar daddy']['status']=='pending'
    assert item(data,'threatened-dreams')['status']=='in_progress'
    assert 'chocolate-mines' not in item(data,'threatened-dreams')['unlocked']
    assert 'cherry' not in item(data,'threatened-dreams')['unlocked']
    data=put(online,'threatened-dreams',unlocked=['feyrist']).json()
    assert data['spot_access']['candia-dessert-dungeons']['status']=='pending'


def test_quest_log_uses_reviewed_parent_entry_without_inventing_game_text(online):
    from app.services.quest_guide import LOG_REFERENCES
    data=online.get('/characters/1/quests',headers=headers()).json()
    barbarian=item(data,'barbarian-test')
    assert barbarian['quest_log']['name']=='The Ice Islands'
    assert barbarian['quest_log']['text_kind']=='reference_summary'
    assert 'Mammoth' in barbarian['milestones'][0]['quest_log']['missions'][-1]
    for slug,ref in LOG_REFERENCES['quests'].items():
        q=item(data,slug)
        assert q['quest_log']['source_url'].startswith('https://')
        assert set(ref['milestones']) <= {m['slug']for m in q['milestones']}
        for m in q['milestones']:
            if m['quest_log']:
                assert m['quest_log']['missions'] and m['quest_log']['hint']
                assert 'game_text' not in m['quest_log']
    assert item(data,'postman')['quest_log']is None
    for q in data['quests']:
        for m in q['milestones']:
            assert len(m['unlocks']['hunts'])==len({h['slug']for h in m['unlocks']['hunts']})
            assert len(m['unlocks']['bosses'])==len({b['name']for b in m['unlocks']['bosses']})
    assert all(q['status']=='unknown' and q['unlocked']==[]for q in data['quests'])


def test_guide_dependencies_and_unlocks_follow_saved_access_not_quest_log_reference(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    q=item(data,'ice-islands')
    assert q['dependency_steps'][0]['key']=='barbarian-test:buddel'
    assert not q['dependency_steps'][0]['unlocked']
    data=put(online,'barbarian-test',unlocked=['buddel']).json()
    assert item(data,'ice-islands')['dependency_steps'][0]['unlocked']
    assert item(data,'ice-islands')['unlocked']==[]
    data=put(online,'wrath-emperor',unlocked=['deep-banuta']).json()
    m=next(m for m in item(data,'wrath-emperor')['milestones']if m['slug']=='deep-banuta')
    target=next(h for h in m['unlocks']['hunts']if h['slug']=='deeper-banuta')
    assert target['name'] and target['status']=='unknown'
    data=put(online,'ape-city',unlocked=['banuta']).json()
    m=next(m for m in item(data,'wrath-emperor')['milestones']if m['slug']=='deep-banuta')
    assert next(h for h in m['unlocks']['hunts']if h['slug']=='deeper-banuta')['status']=='unlocked'
    data=put(online,'liquid-black','completed').json()
    linked=[b for m in item(data,'liquid-black')['milestones']for b in m['unlocks']['bosses']]
    assert linked and all(b['status']=='conditional'for b in linked)


def test_quest_encounters_are_explicit_sourced_and_do_not_infer_progress(online):
    import json
    from pathlib import Path
    from app.services.quest_encounters import ENCOUNTERS
    from app.services.quest_catalog import BY_SLUG
    catalog={c['name']for c in json.loads((Path(__file__).resolve().parents[1]/'catalog.json').read_text())['creatures']}
    data=online.get('/characters/1/quests',headers=headers()).json()
    for slug,ref in ENCOUNTERS['quests'].items():
        assert slug in BY_SLUG and ref['source_url'].startswith('https://')
        entry=item(data,slug)['encounters']
        assert entry['reviewed_at'] and entry['note'] and entry['groups']
        for group in entry['groups']:
            assert group['kind']in ('route','boss','conditional')
            assert len(group['creatures'])==len({c['name']for c in group['creatures']})
            if group['kind']=='conditional':assert group['condition']
            for creature in group['creatures']:
                assert creature['name'].strip()
                if group['kind']!='boss' and creature['name']not in catalog:
                    assert creature['image_url']is None # Quest-only encounters must not get a fabricated asset URL.
    assert item(data,'postman')['encounters']is None
    # Access to an endgame hunting spot must not invent monsters for its quest.
    assert item(data,'secret-library')['encounters']is None
    assert all(q['unlocked']==[] and q['status']=='unknown'for q in data['quests'])
    assert data['summary']['completed']==0


def test_quest_encounters_separate_arenas_and_conditional_monsters(online):
    data=online.get('/characters/1/quests',headers=headers()).json()
    groups=item(data,'new-frontier')['encounters']['groups']
    arena=next(g for g in groups if 'Mortal Combat' in g['title'])
    assert arena['kind']=='boss' and 'Tirecz' in {c['name']for c in arena['creatures']}
    assert not any(c['name']=='Tirecz'for g in groups if g['kind']=='route'for c in g['creatures'])
    triggered=next(g for g in groups if g['kind']=='conditional')
    assert 'Beaver Bait' in triggered['condition']
    squirrel=next(c for c in triggered['creatures']if c['name']=='Enraged Squirrel')
    assert squirrel['image_url']is None # A real quest encounter can be outside the Bestiary catalogue.
    dreams=item(data,'threatened-dreams')['encounters']['groups']
    night=next(g for g in dreams if g['kind']=='conditional')
    assert 'noite' in night['title'] and {c['name']for c in night['creatures']}=={'Dark Faun','Boogy'}
    external=next(g for g in dreams if 'outras linhas' in g['title'])
    assert 'acessos' in external['condition']
    assert not any(g['kind']=='boss'for g in item(data,'ice-islands')['encounters']['groups'])
    data=put(online,'new-frontier','completed').json()
    assert item(data,'secret-library')['encounters']is None
    assert item(data,'new-frontier')['encounters']['groups']==groups


def test_cosmetic_category_preserves_existing_access_progress_and_has_starter_addons(online):
    before=put(online,'service-yalahar',unlocked=['reward']).json()
    yalahar=item(before,'service-yalahar')
    assert 'cosmetics' in yalahar['categories'] and 'hunts' in yalahar['categories']
    assert yalahar['unlocked']==['reward']
    assert yalahar['cosmetic_rewards'] and yalahar['cosmetic_source_url'].startswith('https://')
    citizen=item(before,'citizen-outfits')
    assert citizen['categories']==['cosmetics'] and citizen['required_level']==0
    assert citizen['status']=='unknown' and citizen['unlocked']==[]
    assert all(not m['spots'] and not m['bosses'] for m in citizen['milestones'])
    after=put(online,'citizen-outfits',unlocked=['hat']).json()
    assert item(after,'citizen-outfits')['unlocked']==['hat']
    assert item(after,'service-yalahar')['unlocked']==['reward']
    assert put(online,'citizen-outfits',unlocked=['hat'],who='bob').status_code==404


def test_all_checkpoints_need_explicit_completion_and_reopening_preserves_them(online):
    slug='ice-islands'
    steps=[m['slug']for q in QUESTS if q['slug']==slug for m in q['milestones']]
    data=put(online,slug,'in_progress',steps).json()
    assert item(data,slug)['status']=='in_progress'and data['summary']['completed']==0
    data=put(online,slug,'completed',steps).json()
    assert item(data,slug)['status']=='completed'and data['summary']['completed']==1
    assert set(item(data,slug)['unlocked'])==set(steps)
    assert item(online.get('/characters/1/quests',headers=headers()).json(),slug)['status']=='completed'
    data=put(online,slug,'in_progress',steps).json()
    assert item(data,slug)['status']=='in_progress'and set(item(data,slug)['unlocked'])==set(steps)
    assert data['summary']['completed']==0
    assert item(online.get('/characters/2/quests',headers=headers('bob')).json(),slug)['status']=='unknown'
