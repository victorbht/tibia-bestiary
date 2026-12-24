from datetime import datetime, timezone, timedelta
import pytest
from sqlmodel import select
from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import SharedMarketQuote, MarketObservation, Character
from app.services.account_deletion import request_deletion

A='/characters/1/market'
B='/characters/2/market'
def payload(**extra):
    return dict(dict(name='Gold Token',world='Antica',buy_offer=100,sell_offer=150,reference_price=123,observed_at=datetime.now(timezone.utc).isoformat()),**extra)
def post(client,who='alice',**extra):
    response=client.post((A if who=='alice' else B)+'/observations',headers=headers(who),json=payload(**extra))
    assert response.status_code==200,response.text
    return response.json()
def public(client,endpoint='observations'):
    response=client.get(B+'/'+endpoint+'?scope=community'+('&name=Gold%20Token' if endpoint=='latest' else ''),headers=headers('bob'))
    assert response.status_code==200,response.text
    return response.json()

def test_explicit_sharing_allowlist_and_private_reference(online):
    post(online)
    assert public(online)['total']==0
    with next(app.dependency_overrides[get_session]()) as s:
        char=s.get(Character,1);char.guild_public=False;s.add(char);s.commit()
    own=post(online,shared=True)
    assert own['shared'] and own['reference_price']==123
    shared=public(online)['items'][0]
    assert shared['author_name']=='Alice Char' and shared['buy_offer']==100
    assert shared['reference_price'] is None
    assert set(shared)=={'id','item_name','display_name','world','buy_offer','sell_offer','reference_price','cleared','source','author_name','observed_at','created_at','shared','version'}
    assert online.get(B+'/observations',headers=headers('bob')).json()['total']==0
    for endpoint in ('latest','benchmarks','insights'):
        result=public(online,endpoint)
        assert 'alice-id' not in str(result) and 'character_id' not in str(result)
    assert public(online,'latest')['items'][0]['buy_offer']==100


def test_only_owner_can_edit_remove_or_withdraw(online):
    row=post(online,shared=True)
    path=B+'/observations/'+str(row['id'])
    assert online.put(path,headers=headers('bob'),json=payload()).status_code==404
    assert online.delete(path,headers=headers('bob')).status_code==404
    assert online.put(path+'/sharing',headers=headers('bob'),json={'shared':False}).status_code==404
    path=A+'/observations/'+str(row['id'])
    assert online.put(path,headers=headers(),json=dict(payload(),sell_offer=170)).status_code==200
    assert public(online,'latest')['items'][0]['sell_offer']==170
    assert online.put(path+'/sharing',headers=headers(),json={'shared':False}).status_code==200
    assert public(online)['total']==0
    assert online.get(A+'/observations',headers=headers()).json()['total']==1
    assert online.put(path+'/sharing',headers=headers(),json={'shared':True}).status_code==200
    assert online.delete(path,headers=headers()).status_code==200
    assert public(online)['total']==0
    with next(app.dependency_overrides[get_session]()) as s:assert s.exec(select(SharedMarketQuote)).all()==[]


def test_reject_reference_only_atomically_and_validate_boolean(online):
    for change in ({'buy_offer':None,'sell_offer':None,'shared':True},{'shared':'yes'}):
        response=online.post(A+'/observations',headers=headers(),json=dict(payload(),**change))
        assert response.status_code==422,response.text
    assert online.get(A+'/observations',headers=headers()).json()['total']==0


def test_shared_world_filters_and_trends_ignore_private_quotes(online):
    post(online,shared=True,observed_at=(datetime.now(timezone.utc)-timedelta(hours=1)).isoformat())
    post(online,'bob',shared=True,buy_offer=120,sell_offer=160)
    post(online,shared=True,world='Secura',buy_offer=200,sell_offer=250)
    post(online,buy_offer=999,sell_offer=1000,confirm_unusual=True)
    insights=public(online,'insights')
    assert insights['opportunity_count']==1
    assert insights['opportunities'][0]['gross_gap']==40
    result=online.get(B+'/observations?scope=community&worlds=antica&limit=1',headers=headers('bob')).json()
    assert result['total']==2 and len(result['items'])==1
    filtered=online.get(B+'/insights?scope=community&worlds=Antica',headers=headers('bob')).json()
    assert filtered['opportunity_count']==0
    latest=next(a for a in insights['assets'] if a['key']=='gold token')
    antica=next(q for q in latest['markets'] if q['world']=='Antica')
    assert antica['buy_offer']==120 and antica['buy_change']['delta']==20


@pytest.mark.parametrize('account',[False,True])
def test_deletion_removes_public_contribution(online,account):
    post(online,shared=True)
    if account:
        with next(app.dependency_overrides[get_session]()) as s:request_deletion(s,'alice-id','alice@example.test')
    else:assert online.delete('/characters/1',headers=headers()).status_code==200
    assert public(online)['total']==0


def test_failed_shared_edit_rolls_back_and_offline_does_not_publish(online,monkeypatch):
    row=post(online,shared=True)
    invalid=dict(payload(),buy_offer=None,sell_offer=None,shared=True)
    assert online.put(A+'/observations/'+str(row['id']),headers=headers(),json=invalid).status_code==422
    assert public(online,'latest')['items'][0]['buy_offer']==100
    monkeypatch.setenv('BESTIARY_ONLINE','0')
    assert online.post(A+'/observations',json=payload(shared=True)).status_code==400
    assert online.get(A+'/observations?scope=community').status_code==400
    assert online.get(A+'/observations').json()['total']==1
