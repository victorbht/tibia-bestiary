import pytest
from sqlmodel import select
from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import ItemMarketPrice, ItemNpcValue

BASE = '/characters/1/hunt-analyser'
PRICE = BASE + '/loot-items/market-price'
TEXT = 'Killed Monsters:\n3x dragon\nLooted Items:\n10x a werebear fur'


def test_market_values_are_persistent_and_separate_from_npc_and_analyser(online):
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(ItemNpcValue(item_name='werebear fur', display_name='Werebear Fur', npc_value=185, buyers_json='["Yasir"]'))
        session.commit()
    saved = online.put(PRICE, headers=headers(), json={'name':'a Werebear Fur','price':2000})
    assert saved.status_code == 200, saved.text
    assert saved.json()['unit_market_value'] == 2000
    assert saved.json()['market_value_updated_at']
    preview = online.post(BASE + '/preview', headers=headers(), json={'text':TEXT}).json()['loot_items'][0]
    assert preview['unit_market_value'] == 2000 and preview['unit_npc_value'] == 185
    assert online.post(BASE + '/import', headers=headers(), json={'text':TEXT}).status_code == 200
    data = online.get(BASE + '/loot-items', headers=headers()).json()
    assert data['summary']['estimated_market_value'] == 20000
    assert data['summary']['estimated_npc_value'] == 1850
    assert data['summary']['market_priced_item_types'] == 1
    assert data['items'][0]['total_market_value'] == 20000
    detail = online.get(BASE + '/imports', headers=headers()).json()[0]
    assert detail['loot_items'][0]['unit_market_value'] == 2000
    assert detail['summary']['loot'] is None
    assert detail['summary']['balance'] is None
    assert online.put(PRICE, headers=headers(), json={'name':'WEREBEAR FUR','price':2500}).status_code == 200
    with next(app.dependency_overrides[get_session]()) as session:
        assert len(session.exec(select(ItemMarketPrice)).all()) == 1
    assert online.get(BASE + '/loot-items', headers=headers()).json()['summary']['estimated_market_value'] == 25000


def test_market_price_is_private_and_scoped_to_character(online):
    assert online.put(PRICE, json={'name':'fur','price':1}).status_code == 401
    assert online.put(PRICE, headers=headers('bob'), json={'name':'fur','price':1}).status_code == 404
    assert online.put(PRICE, headers=headers(), json={'name':'werebear fur','price':2000}).status_code == 200
    other = online.post('/characters', headers=headers(), json={'name':'Other Alice'}).json()['id']
    for char_id, identity in [(other, 'alice'), (2, 'bob')]:
        preview = online.post(f'/characters/{char_id}/hunt-analyser/preview', headers=headers(identity), json={'text':TEXT}).json()
        assert preview['loot_items'][0].get('unit_market_value') is None
    online.patch('/online/characters/1/visibility', headers=headers(), json={'public':True})
    assert 'market' not in str(online.get('/online/profiles/1', headers=headers('bob')).json()).lower()


@pytest.mark.parametrize('value', [-1, 1.5, True, '150', 1000000001])
def test_market_price_rejects_invalid_values(online, value):
    assert online.put(PRICE, headers=headers(), json={'name':'werebear fur','price':value}).status_code == 422


def test_zero_price_reset_and_character_deletion(online):
    assert online.put(PRICE, headers=headers(), json={'name':'werebear fur','price':0}).status_code == 200
    preview = online.post(BASE + '/preview', headers=headers(), json={'text':TEXT}).json()['loot_items'][0]
    assert preview['unit_market_value'] == 0
    assert online.put(PRICE, headers=headers(), json={'name':'werebear fur','price':None}).status_code == 200
    assert online.post(BASE + '/preview', headers=headers(), json={'text':TEXT}).json()['loot_items'][0].get('unit_market_value') is None
    assert online.put(PRICE, headers=headers(), json={'name':'werebear fur','price':20}).status_code == 200
    assert online.delete('/characters/1', headers=headers()).status_code == 200
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.exec(select(ItemMarketPrice)).all() == []
