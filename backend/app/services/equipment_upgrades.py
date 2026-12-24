"""Latest asks for a planning scenario, scoped to one world and the viewer's data."""
from types import SimpleNamespace
from sqlmodel import select
from app.models import MarketObservation
from app.services.item_catalog import EQUIPMENT
from app.services.item_market import canonical_item_name
from app.services.system_market_feed import utc
from app.services.market_prices import equipment_purchase_prices
from app.services.online_auth import online_enabled


def purchase_quotes(session,character,world):
    # Legacy explicit-world estimates remain a fallback, never a buy-side bid.
    legacy=equipment_purchase_prices(session,SimpleNamespace(id=character.id,world=world,equipment=character.equipment))
    candidates=[{'item_name':canonical_item_name(p['name']),'world':world,'sell_offer':p['unit_price'],
                 'observed_at':p['updated_at'],'source':p.get('source','equipment_reference'),'id':0} for p in legacy]
    personal=session.exec(select(MarketObservation).where(MarketObservation.character_id==character.id,
        MarketObservation.world.is_not(None))).all()
    for row in personal:
        if row.world.casefold()!=world.casefold():continue
        candidates.append({'item_name':row.item_name,'world':world,'sell_offer':None if row.cleared else row.sell_offer if row.sell_offer is not None else row.reference_price,
            'observed_at':row.observed_at,'source':'personal_reference'if row.sell_offer is None and row.reference_price is not None else'personal','id':row.id})
    if online_enabled():
        from app.services import community_market
        from app.services.market_availability import latest
        candidates+=community_market.latest(session,worlds=[world])+latest(session,[world])
    prices={}
    # Latest record is authoritative, including an explicitly empty sell side.
    dated=[]
    for row in candidates:
        try: dated.append((utc(row['observed_at']),row))
        except (ValueError,TypeError,AttributeError): continue
    for _,row in sorted(dated,key=lambda pair:(pair[0],pair[1].get('source')!='system_capture',abs(pair[1].get('id',0))),reverse=True):
        key=canonical_item_name(row['item_name'])
        if key not in EQUIPMENT or key in prices:continue
        value=row.get('sell_offer')
        prices[key]=None if value is None or value<=0 else {'name':EQUIPMENT[key]['name'],'world':world,'unit_price':value,
            'updated_at':utc(row['observed_at']).isoformat(),'source':row['source'],
            'timestamp_precision':row.get('timestamp_precision')}
    return [p for p in prices.values()if p is not None]
