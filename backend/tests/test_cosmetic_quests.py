from test_online import online,headers
from app.services.quest_catalog import QUESTS,BY_SLUG,MILESTONES,SPOT_REQUIREMENTS,BOSS_REQUIREMENTS
from app.services.quest_expansion import COSMETICS


def test_cosmetics_are_manual_sourced_and_never_gate_unrelated_hunts(online):
    slugs={q['slug']for q in COSMETICS['quests']}
    assert len(slugs)==16
    assert len({q['slug']for q in QUESTS})==len(QUESTS)
    data=online.get('/characters/1/quests',headers=headers()).json()
    by={q['slug']:q for q in data['quests']}
    for slug in slugs:
        quest=by[slug]
        assert quest['categories']==['cosmetics']
        assert quest['status']=='unknown' and quest['unlocked']==[]
        assert quest['cosmetic_rewards'] and quest['source_url'].startswith('https://tibia.gg/')
        assert quest['cosmetic_source_url']==quest['source_url']
        assert quest['notes'] and quest['level_note']
        assert len({m['slug']for m in quest['milestones']})==len(quest['milestones'])
        assert all(not m['spots'] and not m['bosses']for m in quest['milestones'])
        assert set(quest['dependencies'])<=set(MILESTONES)
    for requirements in (*SPOT_REQUIREMENTS.values(),*BOSS_REQUIREMENTS.values()):
        assert all(key.split(':')[0]not in slugs for key in requirements)


def test_level_gates_remain_distinct_from_farming_recommendations_and_late_addons(online):
    assert BY_SLUG['nobleman-outfits']['required_level']==0
    assert BY_SLUG['nobleman-outfits']['recommended_level']==8
    assert BY_SLUG['knight-outfits']['required_level']==0
    assert BY_SLUG['knight-outfits']['recommended_level']==60
    jester=BY_SLUG['jester-outfits']
    assert jester['required_level']is None
    assert '40' in jester['level_note']
    assert '40' in next(m['requirement']for m in jester['milestones']if m['slug']=='hat')
    assert BY_SLUG['wayfarer-outfits']['required_level']==80
    assert BY_SLUG['dream-warrior-outfits']['required_level']==250
    # Bought materials do not require djinn allegiance, boss kills, or optional forging.
    for slug in ('hunter-outfits','barbarian-outfits','knight-outfits','pirate-outfits'):
        assert not BY_SLUG[slug]['dependencies']
    assert len(BY_SLUG['nobleman-outfits']['milestones'])==2 # Each stage represents the appropriate gender variant.
    assert [m['slug']for m in BY_SLUG['wizard-outfits']['milestones']]==['headgear','shoulders']


def test_addons_save_per_character_without_inferring_base_quests_or_rewards(online):
    path='/characters/1/quests/wayfarer-outfits'
    response=online.put(path,headers=headers(),json={'status':'in_progress','unlocked':['cape']})
    assert response.status_code==200,response.text
    by={q['slug']:q for q in response.json()['quests']}
    assert by['wayfarer-outfits']['unlocked']==['cape']
    assert by['wayfarer-outfits']['status']=='in_progress'
    assert by['fathers-burden']['status']=='unknown'
    assert by['wrath-emperor']['status']=='unknown'
    assert online.put(path,headers=headers('bob'),json={'status':'completed','unlocked':[]}).status_code==404
    assert online.put(path,headers=headers(),json={'status':'in_progress','unlocked':['unknown']}).status_code==422
    data=online.put(path,headers=headers(),json={'status':'completed','unlocked':[]}).json()
    assert next(q for q in data['quests']if q['slug']=='wayfarer-outfits')['status']=='completed'
    data=online.get('/characters/2/quests',headers=headers('bob')).json()
    assert next(q for q in data['quests']if q['slug']=='wayfarer-outfits')['status']=='unknown'


def test_pirate_mount_classification_does_not_change_existing_access_or_progress(online):
    response=online.put('/characters/1/quests/pirates-tail',headers=headers(),json={'status':'in_progress','unlocked':['rascacoon']})
    assert response.status_code==200,response.text
    by={q['slug']:q for q in response.json()['quests']}
    pirate=by['pirates-tail']
    assert {'hunts','bosses','qol','cosmetics'}<=set(pirate['categories'])
    assert pirate['unlocked']==['rascacoon'] and len(pirate['milestones'])==3
    assert 'Krakoloss' in str(pirate['cosmetic_rewards'])
    assert pirate['status']=='in_progress'
    assert by['pirate-outfits']['status']=='unknown'
    assert by['wizard-outfits']['quest_log']['name']=='Outfit and Addon Quests'
    assert by['jester-outfits']['quest_log']['name']=='What a foolish Quest'


def test_reward_sprites_cover_cosmetics_and_use_distinct_mount_types():
    import json,struct
    from pathlib import Path
    root=Path(__file__).resolve().parents[2]
    manifest=json.loads((root/'frontend/src/questCosmeticSprites.json').read_text())
    assert set(manifest)=={q['slug'] for q in QUESTS if q.get('cosmetic_rewards')}
    for entries in manifest.values():
        for reward in entries:
            assert reward['source'].startswith('https://tibia.gg/en/wiki/')
            assert set(reward['sprites'])==({'male','female'} if reward['kind']=='outfit' else {'mount'})
            for filename in reward['sprites'].values():
                data=(root/'frontend/src/assets/quest-cosmetics'/filename).read_bytes()
                assert data[:8]==b'\x89PNG\r\n\x1a\n'
                assert struct.unpack('>II',data[16:24])==(64,64)
    assert manifest['bloody-tusks'][0]['sprites']=={'mount':'1866.png'} # Mount, not creature 1867.
    assert manifest['shards-broken-moon'][0]['sprites']=={'mount':'1962.png'} # Mount, not creature 1961.
    assert 'material' in manifest['fathers-burden'][0]['note']


def test_checklist_returns_own_character_gender_without_changing_progress(online):
    before=online.get('/characters/1/quests',headers=headers()).json()['quests']
    for gender in ('male','female'):
        assert online.patch('/characters/1',headers=headers(),json={'gender':gender}).status_code==200
        data=online.get('/characters/1/quests',headers=headers()).json()
        assert data['character']['gender']==gender
        assert data['quests']==before
    assert online.get('/characters/2/quests',headers=headers()).status_code in (403,404)
