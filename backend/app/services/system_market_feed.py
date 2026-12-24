from app.services.market_quote_identity import tagged,blocked_ids
from datetime import datetime,timezone
from sqlmodel import select,func
from app.models import SystemMarketQuote
from app.services.market_time import public_clock


def utc(value):
    value=datetime.fromisoformat(value.replace('Z','+00:00'))if isinstance(value,str)else value
    return value.replace(tzinfo=timezone.utc)if value.tzinfo is None else value.astimezone(timezone.utc)


def order(row):return (utc(row['observed_at']),row.get('source')!='system_capture',abs(row['id']))


def quote(row):
    return tagged({'id':-row.id,'item_name':row.item_name,'display_name':row.display_name,'world':row.world,
        'buy_offer':row.buy_offer,'sell_offer':row.sell_offer,'reference_price':None,'cleared':False,
        'source':'system_capture','author_name':'Coletor do sistema',**public_clock(row.observed_at,row.created_at),'shared':True})


def query(name=None,world=None,worlds=None,start=None,end=None,session=None):
    q=select(SystemMarketQuote).where(SystemMarketQuote.cleared==False)
    if session is not None:q=q.where(SystemMarketQuote.id.not_in(blocked_ids(session,'system')))
    if name:q=q.where(SystemMarketQuote.item_name==name)
    if world:q=q.where(func.lower(SystemMarketQuote.world)==world.strip().lower())
    if worlds:q=q.where(func.lower(SystemMarketQuote.world).in_([w.strip().lower()for w in worlds]))
    if start:q=q.where(SystemMarketQuote.observed_at>=start)
    if end:q=q.where(SystemMarketQuote.observed_at<=end)
    return q


def latest(session,name=None,worlds=None,depth=1):
    rank=select(SystemMarketQuote.id.label('id'),func.row_number().over(partition_by=(SystemMarketQuote.item_name,func.lower(SystemMarketQuote.world)),order_by=(SystemMarketQuote.observed_at.desc(),SystemMarketQuote.id.desc())).label('rank')).where(SystemMarketQuote.cleared==False)
    if name:rank=rank.where(SystemMarketQuote.item_name==name)
    if worlds:rank=rank.where(func.lower(SystemMarketQuote.world).in_([w.strip().lower()for w in worlds]))
    rank=rank.where(SystemMarketQuote.id.not_in(blocked_ids(session,'system'))).subquery()
    return [quote(r)for r in session.exec(select(SystemMarketQuote).join(rank,SystemMarketQuote.id==rank.c.id).where(rank.c.rank<=depth)).all()]
