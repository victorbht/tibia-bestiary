import json
from pathlib import Path
import pytest
from test_online import online,headers
from app.services.character_cosmetics import CATALOG,BY_ID


def set_reward(online,key='citizen',status='owned',addons=None):
    return online.put('/characters/1/cosmetics',headers=headers(),json={'reward_id':key,'reward':{'status':status,'addons':addons or []}})


def test_manual_ownership_is_separate_from_quest_and_boss_progress(online):
    before=online.get('/characters/1/quests',headers=headers()).json()['quests']
    gallery=online.get('/characters/1/cosmetics',headers=headers()).json()
    assert all(r['status']=='unowned' and not r['addons'] for r in gallery['entries'])
    assert gallery['public'] is False and gallery['avatar'] is None
    result=set_reward(online,addons=[1,2]);assert result.status_code==200,result.text
    saved=online.get('/characters/1/cosmetics',headers=headers()).json()
    assert next(r for r in saved['entries'] if r['id']=='citizen')['addons']==[1,2]
    assert online.get('/characters/1/quests',headers=headers()).json()['quests']==before
    assert set_reward(online,status='wanted').status_code==200
    assert online.get('/characters/1/cosmetics',headers=headers('bob')).status_code==404
    assert online.put('/characters/1/cosmetics',headers=headers('bob'),json={'avatar':None}).status_code==404


@pytest.mark.parametrize('payload',[
    {},{'reward_id':'missing','reward':{'status':'owned'}},
    {'reward_id':'citizen'},{'reward':{'status':'owned'}},
    {'reward_id':'citizen','reward':{'status':'owned','addons':[1,1]}},
    {'reward_id':'citizen','reward':{'status':'owned','addons':[True]}},
    {'reward_id':'citizen','reward':{'status':'wanted','addons':[1]}},
    {'reward_id':'krakoloss','reward':{'status':'owned','addons':[1]}},
    {'avatar':'citizen'},{'avatar':'https://invalid.example/image.png'}
])
def test_invalid_cosmetics_cannot_change_avatar_or_catalog(online,payload):
    assert online.put('/characters/1/cosmetics',headers=headers(),json=payload).status_code==422
    assert online.get('/characters/1/cosmetics',headers=headers()).json()['avatar'] is None


def test_avatar_requires_owned_outfit_gender_and_is_cleared_when_ownership_removed(online):
    assert set_reward(online).status_code==200
    assert online.put('/characters/1/cosmetics',headers=headers(),json={'avatar':'citizen'}).status_code==422
    for gender,filename in [('male','128.png'),('female','136.png')]:
        online.patch('/characters/1',headers=headers(),json={'gender':gender})
        result=online.put('/characters/1/cosmetics',headers=headers(),json={'avatar':'citizen'})
        assert result.status_code==200 and result.json()['avatar']['file']==filename
    assert set_reward(online,'krakoloss').status_code==200
    assert online.put('/characters/1/cosmetics',headers=headers(),json={'avatar':'krakoloss'}).status_code==422
    assert set_reward(online,status='unowned').json()['avatar'] is None


def test_public_gallery_hides_plans_progress_and_avatar_until_opt_in(online):
    online.patch('/characters/1',headers=headers(),json={'gender':'male'})
    assert set_reward(online).status_code==200
    assert set_reward(online,'knight','wanted').status_code==200
    online.put('/characters/1/cosmetics',headers=headers(),json={'avatar':'citizen'})
    online.patch('/online/characters/1/visibility',headers=headers(),json={'public':True})
    public=online.get('/online/profiles/1',headers=headers('bob')).json()
    assert public['cosmetics'] is None and public['cosmetic_avatar'] is None
    assert online.patch('/online/characters/1/visibility',headers=headers('bob'),json={'cosmetics_public':True}).status_code==404
    assert online.patch('/online/characters/1/visibility',headers=headers(),json={'cosmetics_public':True}).status_code==200
    public=online.get('/online/profiles/1',headers=headers('bob')).json()
    assert [r['id']for r in public['cosmetics']['entries']]==['citizen']
    assert public['cosmetic_avatar']['file']=='128.png'
    assert all(q['status'] is None and q['completed_steps'] is None for q in public['cosmetics']['entries'][0]['quests'])
    online.patch('/online/characters/1/visibility',headers=headers(),json={'public':False})
    assert online.get('/online/profiles/1',headers=headers('bob')).status_code==404
    own=online.get('/online/profiles/1',headers=headers()).json()
    assert next(r for r in own['cosmetics']['entries']if r['id']=='knight')['status']=='wanted'


def test_rewards_deduplicate_quests_and_use_only_catalogued_boss_relationships(online):
    manifest=json.loads((Path(__file__).resolve().parents[2]/'frontend/src/questCosmeticSprites.json').read_text())
    assert len(CATALOG)==len(BY_ID)
    for slug,rewards in manifest.items():
        for reward in rewards:
            item=BY_ID[reward['source'].rsplit('/',1)[1]]
            assert slug in item['quests'] and item['sprites']==reward['sprites']
    assert set(BY_ID['wayfarer']['quests'])=={'wayfarer-outfits','fathers-burden'}
    rows={r['id']:r for r in online.get('/characters/1/cosmetics',headers=headers()).json()['entries']}
    assert {b['name']for b in rows['krakoloss']['bosses']} >= {"Tentugly's Head",'Ratmiral Blackwhiskers'}
    assert 'Vladrukh' in {b['name']for b in rows['gloom-maw-mount']['bosses']}
    assert not rows['citizen']['bosses']
    assert all(b['quests']for r in rows.values()for b in r['bosses'])
