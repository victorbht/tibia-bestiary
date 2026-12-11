from datetime import datetime,timezone
import pytest
from sqlmodel import select
from test_online import online,headers
from app.main import app
from app.database import get_session
from app.models import Character,MarketObservation
from app.services.market_prices import character_market_prices,equipment_purchase_prices
from app.services.loot_value_relevance import highlight_loot_values
URL='/characters/1/market/observations'
def quote(**kwargs):
    return dict(name='TC',world='Yubra',buy_offer=30000,sell_offer=31000,observed_at=datetime.now(timezone.utc).isoformat(),**kwargs)
def test_history_private_append_only_and_cleanup(online):
    assert online.get(URL).status_code==401
    assert online.get(URL,headers=headers('bob')).status_code==404
    assert online.post(URL,headers=headers('bob'),json=quote()).status_code==404
    for value in (quote(),dict(quote(),buy_offer=30500)):
        response=online.post(URL,headers=headers(),json=value)
        assert response.status_code==200,response.text
    rows=online.get(URL+'?name=Tibia%20Coins&world=yubra',headers=headers()).json()
    assert rows['total']==2 and rows['items'][0]['item_name']=='tibia coin'
    assert rows['items'][0]['buy_offer']==30500
    assert rows['items'][0]['observed_at'].endswith('Z') or rows['items'][0]['observed_at'].endswith('+00:00')
    assert online.get(URL+'?world=Antica',headers=headers()).json()['total']==0
    assert online.delete('/characters/1',headers=headers()).status_code==200
    with next(app.dependency_overrides[get_session]()) as s:
        assert s.exec(select(MarketObservation)).all()==[]
@pytest.mark.parametrize('change',[{'buy_offer':True},{'sell_offer':1.5},{'reference_price':100},{'buy_offer':32000},{'observed_at':'2026-01-01T00:00:00'},{'observed_at':'2099-01-01T00:00:00Z'},{'world':' '},{'buy_offer':None,'sell_offer':None}])
def test_invalid_quote(online,change):
    assert online.post(URL,headers=headers(),json=dict(quote(),**change)).status_code==422

def test_sale_and_purchase_separate_and_world_scoped(online):
    with next(app.dependency_overrides[get_session]()) as s:
        char=s.get(Character,1);char.world='Yubra';s.add(char);s.commit()
    for world,bid,ask in [('Yubra',100,150),('Antica',1000,1500)]:
        assert online.post(URL,headers=headers(),json=dict(quote(),name='a Terra Helmet',world=world,buy_offer=bid,sell_offer=ask)).status_code==200
    with next(app.dependency_overrides[get_session]()) as s:
        assert character_market_prices(s,1,['Terra Helmet'])['terra helmet']['unit_market_value']==100
        assert equipment_purchase_prices(s,s.get(Character,1))[0]['unit_price']==150
    assert online.post(URL,headers=headers(),json=dict(quote(),name='Terra Helmet',reference_price=120,buy_offer=100,sell_offer=150)).status_code==200
    with next(app.dependency_overrides[get_session]()) as s:
        assert character_market_prices(s,1,['terra helmet'])['terra helmet']['unit_market_value']==120

def test_value_highlights_do_not_create_sale_recommendations():
    items=highlight_loot_values([{'name':'valuable','amount':2,'unit_npc_value':6000,'relevance':[{'key':'weekly_task'}]},{'name':'unknown','amount':100}])
    assert [t['key'] for t in items[0]['relevance']]==['weekly_task','loot_value']
    assert items[0]['estimated_loot_value']==12000
    assert items[1]['estimated_loot_value'] is None and not items[1]['is_relevant']

def test_carnisylvans_have_verified_hunt_map_and_access():
    from app.services.hunt_planner import HUNT_SPOTS
    from app.services.world_map import map_point_for_spot
    spot=next(s for s in HUNT_SPOTS if s.slug=='forest-of-life-carnisylvans')
    assert {c.name for c in spot.creatures}=={'Dark Carnisylvan','Poisonous Carnisylvan','Hulking Carnisylvan'}
    assert 'Galthen' in spot.access_notes
    assert map_point_for_spot(spot.slug)['z']==13

def test_market_catalog_latest_and_owned_corrections(online):
    assert online.get('/characters/1/market/assets',headers=headers('bob')).status_code==404
    items=online.get('/characters/1/market/assets?q=terra%20helmet',headers=headers()).json()['items']
    assert any(i['name']=='Terra Helmet' for i in items)
    a=online.post(URL,headers=headers(),json=dict(quote(),world='Yubra')).json()
    b=online.post(URL,headers=headers(),json=dict(quote(),world='Antica',buy_offer=100,sell_offer=200)).json()
    online.post(URL,headers=headers(),json=dict(quote(),world='antica',buy_offer=120,sell_offer=210))
    rows=online.get('/characters/1/market/latest?name=TC',headers=headers()).json()['items']
    assert len(rows)==2 and next(r for r in rows if r['world'].lower()=='antica')['buy_offer']==120
    assert online.put(URL+f"/{a['id']}",headers=headers('bob'),json=quote()).status_code==404
    assert online.put('/characters/2/market/observations/'+str(a['id']),headers=headers('bob'),json=quote()).status_code==404
    edit=online.put(URL+f"/{a['id']}",headers=headers(),json=dict(quote(),buy_offer=29000))
    assert edit.status_code==200 and edit.json()['buy_offer']==29000
    assert online.delete('/characters/2/market/observations/'+str(b['id']),headers=headers('bob')).status_code==404
    assert online.delete(URL+f"/{b['id']}",headers=headers()).status_code==200
    assert online.get(URL,headers=headers()).json()['total']==2


def test_market_reference_assets_are_always_searchable_and_private(online):
    assert online.get('/characters/1/market/benchmarks').status_code==401
    assert online.get('/characters/1/market/benchmarks',headers=headers('bob')).status_code==404
    for name in ('Gold Token','Silver Token'):
        assert any(r['name']==name for r in online.get('/characters/1/market/assets?q='+name,headers=headers()).json()['items'])
    online.post(URL,headers=headers(),json=dict(quote(),name='Gold Token',buy_offer=30000,sell_offer=31000))
    online.post('/characters/2/market/observations',headers=headers('bob'),json=dict(quote(),name='Gold Token',buy_offer=1,sell_offer=2))
    assets=online.get('/characters/1/market/benchmarks',headers=headers()).json()['assets']
    assert [a['name']for a in assets]==['Tibia Coin','Gold Token','Silver Token']
    gold=next(a for a in assets if a['name']=='Gold Token')
    assert len(gold['items'])==1 and gold['items'][0]['buy_offer']==30000
    assert next(a for a in assets if a['name']=='Silver Token')['items']==[]


def test_followed_worlds_filter_before_pagination(online):
    for world in ('Antica','Secura','Yubra'):
        online.post(URL,headers=headers(),json=dict(quote(),world=world))
    result=online.get(URL+'?worlds=antica&worlds=Secura&limit=1',headers=headers()).json()
    assert result['total']==2 and len(result['items'])==1
    assert result['items'][0]['world']in ('Antica','Secura')
    assert online.get(URL+'?worlds=Nonexistent',headers=headers()).json()['total']==0
