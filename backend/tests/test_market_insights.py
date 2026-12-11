from datetime import datetime,timezone,timedelta
from app.services.market_insights import analyze
from test_online import online,headers
from test_market_observations import quote,URL
NOW=datetime(2026,12,11,12,tzinfo=timezone.utc)
def row(id,world,bid,ask,minutes=0,**extra):
    return dict(id=id,item_name='gold token',display_name='Gold Token',world=world,buy_offer=bid,sell_offer=ask,observed_at=(NOW-timedelta(minutes=minutes)).isoformat(),cleared=False,**extra)

def test_directions_compare_only_same_item_and_world_and_opportunity_uses_ask_to_bid():
    data=analyze([row(1,'Antica',80,100,60),row(2,'antica',90,110),row(3,'Secura',140,150),row(4,'Secura',160,170,60)],NOW)
    opportunity=data['opportunities'][0]
    assert opportunity['buy']['world']=='antica' and opportunity['sell']['world']=='Secura'
    assert opportunity['gross_gap']==30 and opportunity['gap_percent']==27.27
    worlds={m['world'].lower():m for m in data['assets'][0]['markets']}
    assert worlds['antica']['buy_change']['direction']=='up'
    assert worlds['secura']['buy_change']['direction']=='down'
    assert worlds['secura']['buy_change']['previous']==160

def test_stale_missing_zero_and_same_time_are_not_fabricated():
    data=analyze([row(1,'Antica',1,2,2000),row(2,'Secura',100,110)],NOW)
    assert not data['opportunities']
    assert analyze([row(1,'Antica',1,2,2000),row(2,'Secura',100,110)],NOW,0)['opportunity_count']==1
    data=analyze([row(1,'Antica',0,0,60),row(2,'Antica',5,10),row(3,'Secura',None,None)],NOW)
    trend=data['assets'][0]['markets'][0]['buy_change']
    assert trend['delta']==5 and trend['percent']is None
    assert analyze([row(1,'Antica',1,2),row(2,'Antica',5,10)],NOW)['assets'][0]['markets'][0]['buy_change']is None
    assert not analyze([row(1,'Antica',1,2)],NOW)['opportunities']

def test_insights_are_owned_filter_worlds_and_refresh_after_correction_or_deletion(online):
    assert online.get('/characters/1/market/insights').status_code==401
    assert online.get('/characters/1/market/insights',headers=headers('bob')).status_code==404
    first=online.post(URL,headers=headers(),json=dict(quote(),name='Gold Token',world='Antica',buy_offer=80,sell_offer=100)).json()
    online.post(URL,headers=headers(),json=dict(quote(),name='Gold Token',world='Secura',buy_offer=140,sell_offer=150))
    online.post('/characters/2/market/observations',headers=headers('bob'),json=dict(quote(),name='Gold Token',world='Otherworld',buy_offer=9999,sell_offer=10000))
    endpoint='/characters/1/market/insights'
    result=online.get(endpoint,headers=headers()).json()
    assert result['opportunities'][0]['gross_gap']==40
    assert online.get(endpoint+'?worlds=Antica',headers=headers()).json()['opportunities']==[]
    online.put(URL+f"/{first['id']}",headers=headers(),json=dict(quote(),name='Gold Token',world='Antica',buy_offer=150,sell_offer=160))
    assert online.get(endpoint,headers=headers()).json()['opportunities']==[]
    assert online.get(endpoint+'?max_age_hours=-1',headers=headers()).status_code==422
    online.delete(URL+f"/{first['id']}",headers=headers())
    assert len(online.get(endpoint,headers=headers()).json()['assets'][0]['markets'])==1
