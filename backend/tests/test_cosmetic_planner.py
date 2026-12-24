from datetime import datetime,timezone,timedelta
from test_online import online,headers
from app.main import app
from app.database import get_session
from app.models import MarketObservation,SharedMarketQuote,Character
from app.services.cosmetic_planner import RECIPES
from app.services.character_cosmetics import BY_ID
from app.services.quest_catalog import BY_SLUG,MILESTONES


def plan(online,reward='citizen',world='Deslumbra',target='remaining'):
    r=online.get(f'/characters/1/cosmetics/{reward}/plan',headers=headers(),params={'world':world,'target':target})
    assert r.status_code==200,r.text
    return r.json()


def quote(name,value,world='Deslumbra',character_id=1,buy=1,shared=False,age=0):
    with next(app.dependency_overrides[get_session]())as session:
        row=MarketObservation(character_id=character_id,item_name=name.casefold(),display_name=name,world=world,buy_offer=buy,sell_offer=value,observed_at=datetime.now(timezone.utc)-timedelta(hours=age))
        session.add(row);session.flush()
        if shared:session.add(SharedMarketQuote(observation_id=row.id,character_id=character_id,owner_id='alice-id'if character_id==1 else'bob-id',author_name='Public contributor'))
        session.commit()


def test_material_references_match_real_reward_and_milestone_catalogues():
    assert set(RECIPES)=={'citizen','nobleman','knight','oriental','pirate'}
    for rid,recipe in RECIPES.items():
        assert rid in BY_ID and recipe['source_url'].startswith('https://tibia.gg/en/wiki/')
        assert recipe['reviewed_at'] and recipe['note']
        for section in recipe['stages']:
            assert set(section['milestones'])<={m['slug']for m in BY_SLUG[recipe['quest_slug']]['milestones']}
            assert set(section['access'])<=set(MILESTONES)
            assert all(i['quantity']>0 and i['tradeable'] for i in section['items'])
            assert section['personal_actions']


def test_missing_prices_are_unknown_and_planning_is_read_only(online):
    before=online.get('/characters/1/quests',headers=headers()).json()
    data=plan(online)
    assert data['budget']=={'known_subtotal':0,'estimated_total':None,'missing_quotes':4,'stale_quotes':0,'unreviewed_stages':0,'complete':False}
    assert all(i['unit_price'] is None and i['cost']is None for i in data['items'])
    assert data['next_step']['slug']=='backpack'
    assert online.get('/characters/1/quests',headers=headers()).json()==before
    assert online.get('/characters/1/cosmetics/citizen/plan',headers=headers('bob')).status_code==404
    assert online.get('/characters/1/cosmetics/citizen/plan').status_code==401
    assert online.get('/characters/1/cosmetics/missing/plan',headers=headers()).status_code==404
    assert online.get('/characters/1/cosmetics/citizen/plan',headers=headers(),params={'target':'base'}).status_code==422
    assert online.get('/characters/1/cosmetics/citizen/plan',headers=headers(),params={'world':'<script>'}).status_code==422


def test_purchase_cost_uses_latest_asks_correct_world_and_shared_prices(online):
    quote('Minotaur Leather',999,age=3)
    quote('Minotaur Leather',20,buy=10,character_id=2,shared=True)
    quote('Chicken Feather',3,buy=1)
    quote('Honeycomb',8,buy=2)
    quote('Legion Helmet',99,world='Antica')
    partial=plan(online)
    assert partial['budget']['known_subtotal']==2700 and partial['budget']['missing_quotes']==1
    quote('Legion Helmet',100,buy=50)
    data=plan(online)
    assert data['budget']['estimated_total']==2800 and data['budget']['complete'] is True
    assert plan(online,world='Antica')['budget']['known_subtotal']==99
    assert plan(online,world='Antica')['budget']['missing_quotes']==3
    quote('Minotaur Leather',None,buy=10)
    data=plan(online);assert next(i for i in data['items']if i['name']=='Minotaur Leather')['unit_price']is None
    assert data['budget']['estimated_total']is None


def test_private_prices_do_not_leak_and_old_asks_are_explicitly_historical(online):
    quote('Minotaur Leather',50,character_id=2)
    assert next(i for i in plan(online)['items']if i['name']=='Minotaur Leather')['unit_price'] is None
    quote('Minotaur Leather',20,age=30)
    data=plan(online)
    assert data['budget']['stale_quotes']==1
    assert next(i for i in data['items']if i['name']=='Minotaur Leather')['quote']['stale'] is True
    online.patch('/characters/1',headers=headers(),json={'world':'Deslumbra'})
    assert plan(online,world='')['world']=='Deslumbra'


def test_owned_addons_and_delivered_materials_are_not_charged_twice(online):
    online.put('/characters/1/cosmetics',headers=headers(),json={'reward_id':'citizen','reward':{'status':'owned','addons':[1]}})
    data=plan(online)
    assert 'Minotaur Leather' not in [i['name']for i in data['items']]
    assert data['next_step']['slug']=='hat'
    assert plan(online,target='addon1')['budget']['estimated_total']==0
    online.put('/characters/1/quests/knight-outfits',headers=headers(),json={'status':'in_progress','unlocked':['helmet-items']})
    helmet=plan(online,'knight','Deslumbra','addon2')
    assert helmet['items']==[] and helmet['personal_actions'] and helmet['access']
    assert helmet['next_step']['quest_slug']=='ape-city'


def test_fixed_npc_fees_and_crafting_alternatives_are_separate(online):
    noble=plan(online,'nobleman');assert noble['budget']['estimated_total']==300000 and noble['npc_fees']==300000
    online.put('/characters/1/quests/nobleman-outfits',headers=headers(),json={'status':'in_progress','unlocked':['head']})
    assert plan(online,'nobleman')['budget']['estimated_total']==150000
    knight=plan(online,'knight')
    assert {'Iron Ore','Huge Chunk of Crude Iron','Perfect Behemoth Fang',"Flask of Warrior's Sweat",'Piece of Royal Steel'}=={i['name']for i in knight['items']}
    assert not {'Giant Sword','Crown Armor'}&{i['name']for i in knight['items']}
    oriental=plan(online,'oriental')
    assert not {'Boots of Haste','Mystic Turban'}&{i['name']for i in oriental['items']}
    assert oriental['access']==[] # Buying Coral Comb doesn't force Calassa access.
    pirate=plan(online,'pirate')
    assert {a['slug']for a in pirate['access']}=={'meriana','nargor'}
    assert len([i for i in pirate['items']if i['quantity']==1])==4
    assert pirate['budget']['unreviewed_stages']==1
    rows=online.get('/characters/1/cosmetics',headers=headers()).json()['entries']
    assert {b['name']for r in rows if r['id']=='pirate'for b in r['bosses']}=={'Lethal Lissy','Ron the Ripper','Brutus Bloodbeard','Deadeye Devious'}


def test_unreviewed_rewards_show_pending_steps_without_fabricated_cost(online):
    data=plan(online,'warmaster')
    assert data['materials_reviewed'] is False and data['steps'] and data['next_step']
    assert data['budget']['complete'] is False and data['budget']['estimated_total'] is None


def test_new_empty_order_book_invalidates_old_ask_and_system_clock_stays_coarse(online):
    from app.models import SystemMarketAvailability
    from app.services.market_time import approximate
    quote('Minotaur Leather',50,age=2,shared=True)
    now=approximate(datetime.now(timezone.utc))
    with next(app.dependency_overrides[get_session]())as session:
        session.add(SystemMarketAvailability(collector_id=1,fingerprint='planner-test',source_sha256='a'*64,payload_hash='b'*64,item_name='minotaur leather',display_name='Minotaur Leather',world='Deslumbra',buy_offer=20,sell_offer=None,empty_sell=True,empty_buy=False,observed_at=now,created_at=now))
        session.commit()
    item=next(i for i in plan(online)['items']if i['name']=='Minotaur Leather')
    assert item['unit_price']is None and item['quote']['availability']=='no_sell'
    assert item['quote']['timestamp_precision']=='10_minutes' and item['quote']['recency_label']
    assert item['quote']['observed_at'].endswith('00+00:00')
