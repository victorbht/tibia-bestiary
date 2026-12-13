from datetime import datetime, timezone, timedelta
from test_online import online, headers

BASE='/characters/1/market'

def payload(**changes):
    return dict(dict(name='Gold Token',world='Yubra',buy_offer=100,sell_offer=150,
                     observed_at=datetime.now(timezone.utc).isoformat()),**changes)

def post(client,**changes):
    response=client.post(BASE+'/observations',headers=headers(),json=payload(**changes))
    assert response.status_code==200,response.text
    return response.json()

def check(client,body,query=''):
    response=client.post(BASE+'/observations/check'+query,headers=headers(),json=body)
    assert response.status_code==200,response.text
    return response.json()


def test_price_review_is_read_only_and_explicit_confirmation_is_required(online):
    assert online.post(BASE+'/observations/check',json=payload()).status_code==401
    post(online)
    draft=payload(buy_offer=1000,sell_offer=1500)
    result=check(online,draft)
    assert {w['side'] for w in result['warnings']}=={'buy_offer','sell_offer'}
    assert result['warnings'][0]['reference']==100
    assert result['warnings'][0]['samples']==1
    assert online.get(BASE+'/observations',headers=headers()).json()['total']==1
    assert online.post(BASE+'/observations',headers=headers(),json=draft).status_code==409
    assert online.get(BASE+'/observations',headers=headers()).json()['total']==1
    assert online.post(BASE+'/observations',headers=headers(),json=dict(draft,confirm_unusual='true')).status_code==422
    assert online.post(BASE+'/observations',headers=headers(),json=dict(draft,confirm_unusual=True)).status_code==200
    assert online.get(BASE+'/observations',headers=headers()).json()['total']==2


def test_item_world_offer_side_and_zero_or_missing_reference_are_independent(online):
    post(online)
    assert not check(online,payload(world='Antica',buy_offer=10000,sell_offer=15000))['warnings']
    assert not check(online,payload(name='Silver Token',buy_offer=10000,sell_offer=15000))['warnings']
    result=check(online,payload(name='a gold token',world='yubra',buy_offer=None,sell_offer=1500))
    assert len(result['warnings'])==1 and result['warnings'][0]['side']=='sell_offer'
    assert not check(online,payload(buy_offer=None,sell_offer=None,reference_price=10000))['warnings']
    assert check(online,payload(buy_offer=0))['warnings'][0]['percent']==-100
    post(online,name='Silver Token',buy_offer=0,sell_offer=None)
    assert not check(online,payload(name='Silver Token',buy_offer=10000,sell_offer=None))['warnings']
    assert online.post(BASE+'/observations',headers=headers(),json=payload(buy_offer=200,sell_offer=150,confirm_unusual=True)).status_code==422


def test_other_accounts_private_history_is_not_used_or_exposed(online):
    b='/characters/2/market/observations'
    response=online.post(b,headers=headers('bob'),json=payload(reference_price=777))
    assert response.status_code==200
    draft=payload(buy_offer=1000,sell_offer=1500)
    assert not check(online,draft)['warnings']
    assert online.put(b+f"/{response.json()['id']}/sharing",headers=headers('bob'),json={'shared':True}).status_code==200
    result=check(online,draft)
    assert len(result['warnings'])==2
    assert '777' not in str(result) and 'bob-id' not in str(result) and 'Bob Char' not in str(result)
    assert online.post('/characters/2/market/observations/check',headers=headers(),json=draft).status_code==404


def test_reviews_use_own_account_history_and_edits_never_compare_to_themselves(online):
    other=online.post('/characters',headers=headers(),json={'name':'Private Quote History','guild_public':False}).json()['id']
    assert online.post(f'/characters/{other}/market/observations',headers=headers(),json=payload()).status_code==200
    assert check(online,payload(buy_offer=1000,sell_offer=1500))['warnings']
    original=post(online,name='Silver Token',buy_offer=10000,sell_offer=15000)
    draft=payload(name='Silver Token',buy_offer=1000,sell_offer=1500)
    assert not check(online,draft,f"?observation_id={original['id']}")['warnings']
    assert online.post('/characters/2/market/observations/check?observation_id='+str(original['id']),headers=headers('bob'),json=draft).status_code==404
    assert online.put(BASE+'/observations/'+str(original['id']),headers=headers(),json=draft).status_code==200


def test_backdated_review_excludes_future_and_stale_observations(online):
    now=datetime.now(timezone.utc)
    post(online,observed_at=(now-timedelta(days=40)).isoformat())
    assert not check(online,payload(buy_offer=10000,sell_offer=15000))['warnings']
    post(online,observed_at=now.isoformat())
    assert not check(online,payload(buy_offer=10000,sell_offer=15000,observed_at=(now-timedelta(days=5)).isoformat()))['warnings']


def test_median_limits_influence_of_one_outlier_and_edit_guard_is_atomic(online):
    for value in [100,102,98,101,10000]:
        post(online,buy_offer=value,sell_offer=value+50,confirm_unusual=True)
    result=check(online,payload(buy_offer=1000,sell_offer=1500))
    buy=next(w for w in result['warnings']if w['side']=='buy_offer')
    assert buy['reference']==101 and buy['samples']==5
    original=post(online,buy_offer=110,sell_offer=160)
    body=payload(buy_offer=1000,sell_offer=1500)
    path=BASE+'/observations/'+str(original['id'])
    assert online.put(path,headers=headers(),json=body).status_code==409
    rows=online.get(BASE+'/observations',headers=headers()).json()['items']
    assert next(r for r in rows if r['id']==original['id'])['buy_offer']==110
    assert online.put(path,headers=headers(),json=dict(body,confirm_unusual=True)).status_code==200
