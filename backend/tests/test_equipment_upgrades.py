from datetime import datetime,timedelta,timezone
from test_online import online,headers
from app.database import get_session
from app.main import app
from app.models import Character,MarketObservation,SharedMarketQuote


def setup(online,monkeypatch):
    monkeypatch.setattr('app.services.worlds.get_worlds',lambda:{'names':['Antica','Deslumbra']})
    r=online.patch('/characters/1',headers=headers(),json={'world':'Deslumbra','level':500,'vocation':'Elite Knight','equipment':{'active_id':'actual','sets':[{'id':'actual','name':'Equipado','slots':{'body':{'name':'Prismatic Armor','catalog_name':'Prismatic Armor'}}}]}})
    assert r.status_code==200,r.text
    return r.json()['equipment']


def plan():
    return {'name':'Proteção de fogo','world':'Deslumbra','priority':'high','target':{'id':'preview','name':'Meu upgrade','slots':{'body':{'name':'Falcon Plate','catalog_name':'Falcon Plate','tier':1}}}}


def test_private_upgrade_crud_preserves_active_equipment_and_stale_editor(online,monkeypatch):
    before=setup(online,monkeypatch)
    path='/characters/1/equipment-upgrades/goal-1'
    assert online.put(path,headers=headers('bob'),json=plan()).status_code==404
    r=online.put(path,headers=headers(),json=plan())
    assert r.status_code==200,r.text
    assert r.json()['target']['slots']['body']['armor']>0
    saved=online.get('/characters/1',headers=headers()).json()['equipment']
    assert saved['active_id']==before['active_id'] and saved['sets']==before['sets']
    assert len(saved['upgrade_plans'])==1
    assert online.get('/characters/1/equipment-upgrades',headers=headers('bob')).status_code==404
    update=plan();update['priority']='low';update['name']='Depois da próxima hunt'
    assert online.put(path,headers=headers(),json=update).status_code==200
    # Editor opened before the plan existed cannot remove it when saving a set.
    assert online.patch('/characters/1',headers=headers(),json={'equipment':before}).status_code==200
    plans=online.get('/characters/1/equipment-upgrades',headers=headers()).json()['items']
    assert len(plans)==1 and plans[0]['priority']=='low'
    online.patch('/online/characters/1/visibility',headers=headers(),json={'public':True,'equipment_public':True})
    public=online.get('/online/profiles/1',headers=headers('bob')).json()
    assert 'upgrade_plans' not in str(public) and 'Depois da próxima hunt' not in str(public)
    assert online.delete(path,headers=headers('bob')).status_code==404
    assert online.delete(path,headers=headers()).status_code==200
    assert online.get('/characters/1/equipment-upgrades',headers=headers()).json()['items']==[]
    assert online.get('/characters/1',headers=headers()).json()['equipment']['sets']==before['sets']


def test_upgrade_rejects_incompatible_targets_and_invalid_world(online,monkeypatch):
    setup(online,monkeypatch)
    invalid=plan();invalid['world']='Inventado'
    assert online.put('/characters/1/equipment-upgrades/a',headers=headers(),json=invalid).status_code==422
    invalid=plan();invalid['target']['slots']={'head':{'name':'Falcon Plate','catalog_name':'Falcon Plate'}}
    assert online.put('/characters/1/equipment-upgrades/a',headers=headers(),json=invalid).status_code==422
    invalid=plan();invalid['target']['slots']={'weapon':{'name':'Soulbleeder','catalog_name':'Soulbleeder'}}
    assert online.put('/characters/1/equipment-upgrades/a',headers=headers(),json=invalid).status_code==422
    assert online.get('/characters/1/equipment-upgrade-prices?world=Inventado',headers=headers()).status_code==422
    assert online.get('/characters/1/equipment-upgrades',headers=headers()).json()['items']==[]


def test_purchase_quote_uses_latest_ask_world_and_empty_sell_side(online,monkeypatch):
    setup(online,monkeypatch)
    now=datetime.now(timezone.utc)
    with next(app.dependency_overrides[get_session]()) as session:
        for delta,world,bid,ask in ((-3,'Deslumbra',200,300),(-2,'Antica',100,150),(-1,'Deslumbra',250,400)):
            session.add(MarketObservation(character_id=1,item_name='falcon plate',display_name='Falcon Plate',world=world,buy_offer=bid,sell_offer=ask,observed_at=now+timedelta(minutes=delta)))
        session.commit()
    path='/characters/1/equipment-upgrade-prices?world='
    assert online.get(path+'Deslumbra',headers=headers('bob')).status_code==404
    result=online.get(path+'Deslumbra',headers=headers()).json()
    assert result['items'][0]['unit_price']==400 and result['price_side']=='sell_offer'
    assert online.get(path+'Antica',headers=headers()).json()['items'][0]['unit_price']==150
    with next(app.dependency_overrides[get_session]()) as session:
        row=MarketObservation(character_id=2,item_name='falcon plate',display_name='Falcon Plate',world='Deslumbra',buy_offer=280,sell_offer=350,observed_at=now)
        session.add(row);session.flush()
        session.add(SharedMarketQuote(observation_id=row.id,character_id=2,owner_id='bob-id',author_name='Bob Char'))
        session.commit()
    assert online.get(path+'Deslumbra',headers=headers()).json()['items'][0]['unit_price']==350
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(MarketObservation(character_id=1,item_name='falcon plate',display_name='Falcon Plate',world='Deslumbra',buy_offer=290,sell_offer=None,observed_at=now+timedelta(minutes=1)))
        session.commit()
    assert online.get(path+'Deslumbra',headers=headers()).json()['items']==[]


def test_undated_legacy_estimate_does_not_break_price_lookup(online,monkeypatch):
    setup(online,monkeypatch)
    with next(app.dependency_overrides[get_session]()) as session:
        character=session.get(Character,1)
        equipment=dict(character.equipment)
        equipment['prices']=[{'name':'Falcon Plate','world':'Deslumbra','unit_price':123,'updated_at':'unknown'}]
        character.equipment=equipment
        session.add(character);session.commit()
    response=online.get('/characters/1/equipment-upgrade-prices?world=Deslumbra',headers=headers())
    assert response.status_code==200,response.text
    assert response.json()['items']==[]
