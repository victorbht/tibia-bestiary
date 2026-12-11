from sqlmodel import select
from test_online import online,headers
from test_community_market import post,public,A,B,payload
from app.database import get_session
from app.main import app
from app.models import SharedMarketQuote,AccountDeletion,MarketObservation
from app.services.community_market import backfill_shared_quotes


def test_backfill_publishes_old_offers_once_preserves_timestamp_and_private_reference(online,monkeypatch):
    row=post(online)
    post(online,world='Secura',buy_offer=None,sell_offer=None)
    post(online,'bob')
    with next(app.dependency_overrides[get_session]())as session:
        session.add(AccountDeletion(owner_id='bob-id'));session.commit()
    monkeypatch.setenv('BESTIARY_MARKET_SHARED','1')
    with next(app.dependency_overrides[get_session]())as session:
        assert backfill_shared_quotes(session)==1;session.commit()
        assert backfill_shared_quotes(session)==0;session.commit()
        assert len(session.exec(select(SharedMarketQuote)).all())==1
    result=online.get(A+'/observations?scope=community',headers=headers()).json()['items']
    assert len(result)==1 and result[0]['observed_at']==row['observed_at']
    assert result[0]['reference_price'] is None
    assert online.get(A+'/observations',headers=headers()).json()['items'][0]['reference_price']==123


def test_new_quotes_are_shared_even_from_old_clients_but_deletion_removes_them(online,monkeypatch):
    monkeypatch.setenv('BESTIARY_MARKET_SHARED','1')
    assert online.get(A+'/policy',headers=headers()).json()['automatic_sharing']
    row=post(online,shared=False)
    assert row['shared'] and public(online)['total']==1
    assert online.put(A+'/observations/'+str(row['id'])+'/sharing',headers=headers(),json={'shared':False}).status_code==409
    assert online.put(A+'/observations/'+str(row['id']),headers=headers(),json=dict(payload(),sell_offer=180,shared=False)).json()['shared']
    assert public(online)['items'][0]['sell_offer']==180
    assert online.delete(A+'/observations/'+str(row['id']),headers=headers()).status_code==200
    assert public(online)['total']==0
    personal=post(online,buy_offer=None,sell_offer=None)
    assert not personal['shared'] and public(online)['total']==0


def test_disabled_or_offline_policy_does_not_backfill(online,monkeypatch):
    post(online)
    with next(app.dependency_overrides[get_session]())as session:
        assert backfill_shared_quotes(session)==0
        monkeypatch.setenv('BESTIARY_MARKET_SHARED','1');monkeypatch.setenv('BESTIARY_ONLINE','0')
        assert backfill_shared_quotes(session)==0
        assert session.exec(select(SharedMarketQuote)).all()==[]
