from app.services.system_market_feed import order as quote_order
from datetime import datetime,timezone,timedelta
from collections import defaultdict

def time_value(value):
    value=datetime.fromisoformat(value.replace('Z','+00:00'))if isinstance(value,str)else value
    return value.replace(tzinfo=timezone.utc)if value.tzinfo is None else value.astimezone(timezone.utc)

def movement(current,previous,side):
    a=current.get(side);b=previous.get(side)if previous else None
    if a is None or b is None or current.get('cleared')or previous.get('cleared')or time_value(current['observed_at'])<=time_value(previous['observed_at']):return None
    delta=a-b
    return {'delta':delta,'percent':round(delta/b*100,2)if b else None,'previous':b,'previous_at':previous['observed_at'],'previous_source':previous.get('source'),'direction':'up'if delta>0 else'down'if delta<0 else'flat'}

def analyze(rows,now=None,max_age_hours=24):
    now=now or datetime.now(timezone.utc);groups=defaultdict(list)
    for row in rows:
        if row.get('world'):groups[(row['item_name'],row['world'].casefold())].append(row)
    assets={}
    for (key,_),history in groups.items():
        history.sort(key=quote_order,reverse=True)
        current=history[0];previous=history[1]if len(history)>1 else None
        market={**current,'buy_change':movement(current,previous,'buy_offer'),'sell_change':movement(current,previous,'sell_offer'),'stale':max_age_hours>0 and time_value(current['observed_at'])<now-timedelta(hours=max_age_hours)}
        item=assets.setdefault(key,{'key':key,'name':current['display_name'],'markets':[]});item['markets'].append(market)
    opportunities=[]
    for asset in assets.values():
        valid=[r for r in asset['markets']if not r['stale']and not r.get('cleared')]
        asks=[r for r in valid if r.get('sell_offer')is not None]
        bids=[r for r in valid if r.get('buy_offer')is not None]
        low=min(asks,key=lambda r:r['sell_offer'])if asks else None
        high=max(bids,key=lambda r:r['buy_offer'])if bids else None
        asset['best_buy']=low;asset['best_sell']=high
        if low and high and low['world'].casefold()!=high['world'].casefold()and high['buy_offer']>low['sell_offer']:
            gap=high['buy_offer']-low['sell_offer']
            opportunities.append({'key':asset['key'],'name':asset['name'],'buy':low,'sell':high,'gross_gap':gap,'gap_percent':round(gap/low['sell_offer']*100,2)if low['sell_offer']else None})
    opportunities.sort(key=lambda r:(r['gap_percent']if r['gap_percent']is not None else -1,r['gross_gap']),reverse=True)
    return {'assets':sorted(assets.values(),key=lambda a:a['key']),'opportunities':opportunities[:20],'opportunity_count':len(opportunities),'max_age_hours':max_age_hours,'checked_at':now.isoformat()}
