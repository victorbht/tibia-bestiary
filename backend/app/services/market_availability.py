from app.services.market_quote_identity import tagged,blocked_ids
"""Public, coarse observations of visible order availability, never zero prices."""
from datetime import datetime,timezone,timedelta
from fastapi import HTTPException
from sqlmodel import select,func
from app.models import SystemMarketAvailability
from app.services.market_time import approximate,public_clock
from app.services.system_market_feed import order,utc


def record_snapshot(session,collector_id,capture,fingerprint,payload_hash,item_name,world):
    row=session.exec(select(SystemMarketAvailability).where(SystemMarketAvailability.fingerprint==fingerprint)).first()
    if row:
        if row.payload_hash!=payload_hash:raise HTTPException(409,'A imagem já possui outra observação de ofertas.')
        return row
    row=SystemMarketAvailability(collector_id=collector_id,fingerprint=fingerprint,source_sha256=capture.source_sha256,payload_hash=payload_hash,
        item_name=item_name,display_name=capture.name,world=world.capitalize(),
        buy_offer=capture.buy_offer,sell_offer=capture.sell_offer,empty_buy=capture.buy_offer is None,empty_sell=capture.sell_offer is None,
        observed_at=approximate(capture.observed_at),created_at=approximate(datetime.now(timezone.utc)))
    session.add(row)
    return row


def state(row):
    return 'no_offers'if row.empty_buy and row.empty_sell else'no_buy'if row.empty_buy else'no_sell'if row.empty_sell else'available'


def public(row):
    return tagged({'id':-(1_000_000_000_000+row.id),'item_name':row.item_name,'display_name':row.display_name,'world':row.world,
        'buy_offer':row.buy_offer,'sell_offer':row.sell_offer,'empty_buy':row.empty_buy,'empty_sell':row.empty_sell,
        'availability_state':state(row),'record_type':'availability','source':'system_capture','author_name':'Coletor do sistema','cleared':False,
        **public_clock(row.observed_at,row.created_at)})


def latest(session,worlds=None):
    rank=select(SystemMarketAvailability.id.label('id'),func.row_number().over(partition_by=(SystemMarketAvailability.item_name,func.lower(SystemMarketAvailability.world)),order_by=(SystemMarketAvailability.observed_at.desc(),SystemMarketAvailability.id.desc())).label('rank')).where(SystemMarketAvailability.cleared==False)
    if worlds:rank=rank.where(func.lower(SystemMarketAvailability.world).in_([w.strip().lower()for w in worlds]))
    rank=rank.where(SystemMarketAvailability.id.not_in(blocked_ids(session,'availability'))).subquery()
    return [public(r)for r in session.exec(select(SystemMarketAvailability).join(rank,rank.c.id==SystemMarketAvailability.id).where(rank.c.rank==1)).all()]


def merge_quotes(quotes,snapshots):
    # One latest snapshot per asset/world; an empty side invalidates its older price.
    by_key={}
    for row in sorted([*quotes,*snapshots],key=order,reverse=True):
        key=(row['item_name'],row['world'].casefold())
        by_key.setdefault(key,row)
    return list(by_key.values())


def signals(rows,max_age_hours=24,now=None):
    cutoff=(now or datetime.now(timezone.utc))-timedelta(hours=max_age_hours)if max_age_hours else None
    return sorted([r for r in rows if r.get('availability_state')in ('no_buy','no_sell','no_offers')and(cutoff is None or utc(r['observed_at'])>=cutoff)],key=order,reverse=True)


def simulation_references(quotes,snapshots):
    # Historical asks are optional scenario inputs, never claims of current stock.
    available=[r for r in [*quotes,*snapshots]if r.get('sell_offer')is not None and r['sell_offer']>0]
    refs=merge_quotes(available,[])
    states={(r['item_name'],r['world'].casefold()):r for r in snapshots}
    for row in refs:
        snapshot=states.get((row['item_name'],row['world'].casefold()))
        if snapshot and utc(snapshot['observed_at'])>=utc(row['observed_at']):
            row={**row,'latest_availability_state':snapshot['availability_state'],'availability_observed_at':snapshot['observed_at']}
        yield row
