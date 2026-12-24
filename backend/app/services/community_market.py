from app.services.market_quote_identity import tagged,blocked_ids
import os
from datetime import datetime,timezone
from fastapi import HTTPException
from sqlmodel import select,func
from app.models import MarketObservation,SharedMarketQuote,Character,AccountDeletion
from app.services.online_auth import online_enabled
from app.services import system_market_feed as system_feed

def require_community():
    if not online_enabled():raise HTTPException(400,'O compartilhamento de cotações está disponível no serviço online.')

def utc(value):return value.replace(tzinfo=timezone.utc)if value.tzinfo is None else value.astimezone(timezone.utc)

def automatic_sharing():
    return online_enabled() and os.getenv('BESTIARY_MARKET_SHARED','1')=='1'


def backfill_shared_quotes(session):
    if not automatic_sharing():return 0
    from sqlalchemy import literal,or_
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    from sqlalchemy.dialects.sqlite import insert as sqlite_insert
    insert=pg_insert if session.bind.dialect.name=='postgresql'else sqlite_insert
    rows=select(MarketObservation.id,Character.id,Character.owner_id,Character.name,literal(datetime.now(timezone.utc))).join(Character,Character.id==MarketObservation.character_id).where(
        MarketObservation.cleared==False,or_(MarketObservation.buy_offer.is_not(None),MarketObservation.sell_offer.is_not(None)),
        Character.owner_id.is_not(None),Character.owner_id!='',Character.owner_id.not_in(select(AccountDeletion.owner_id)))
    statement=insert(SharedMarketQuote).from_select(['observation_id','character_id','owner_id','author_name','shared_at'],rows).on_conflict_do_nothing(index_elements=['observation_id'])
    return len(session.execute(statement.returning(SharedMarketQuote.id)).scalars().all())


def sharing(session,row,character,value=None,*,remove=False):
    if automatic_sharing() and not remove:
        value=not row.cleared and (row.buy_offer is not None or row.sell_offer is not None)
    shared=session.exec(select(SharedMarketQuote).where(SharedMarketQuote.observation_id==row.id)).first()
    if value is True:
        require_community()
        if row.cleared or row.buy_offer is None and row.sell_offer is None:raise HTTPException(422,'Compartilhe uma oferta de compra ou venda. A referência pessoal de valor é privada.')
        if not character.owner_id:raise HTTPException(403,'Entre na conta responsável pelo personagem.')
        if shared is None:shared=SharedMarketQuote(observation_id=row.id,character_id=character.id,owner_id=character.owner_id,author_name=character.name)
        shared.author_name=character.name;session.add(shared)
    elif shared and (value is False or row.cleared or row.buy_offer is None and row.sell_offer is None):session.delete(shared)
    session.flush()

def personal_rows(session,rows):
    ids=[r.id for r in rows]
    published=set(session.exec(select(SharedMarketQuote.observation_id).where(SharedMarketQuote.observation_id.in_(ids))).all())if ids else set()
    return [{**r.model_dump(),'observed_at':utc(r.observed_at),'created_at':utc(r.created_at),'shared':r.id in published}for r in rows]

def quote(row,shared):
    # Explicit allowlist: never expose owner ids, character ids, source observation
    # ids or personal reference prices, even for private characters.
    return tagged({'id':shared.id,'item_name':row.item_name,'display_name':row.display_name,'world':row.world,'buy_offer':row.buy_offer,'sell_offer':row.sell_offer,'reference_price':None,'cleared':False,'source':'market_capture'if row.source=='market_capture'else'community','author_name':shared.author_name,'observed_at':utc(row.observed_at),'created_at':utc(shared.shared_at),'shared':True})

def base(session=None):
    require_community()
    query=select(MarketObservation,SharedMarketQuote).join(SharedMarketQuote,SharedMarketQuote.observation_id==MarketObservation.id).where(MarketObservation.cleared==False)
    if session is not None:query=query.where(SharedMarketQuote.id.not_in(blocked_ids(session,'community')))
    return query

def metadata(session):
    from app.models import SystemMarketQuote,SystemMarketAvailability
    require_community()
    pairs=session.exec(select(MarketObservation.item_name,MarketObservation.world).join(SharedMarketQuote,SharedMarketQuote.observation_id==MarketObservation.id).where(MarketObservation.cleared==False).distinct()).all()
    pairs+=session.exec(select(SystemMarketQuote.item_name,SystemMarketQuote.world).where(SystemMarketQuote.cleared==False).distinct()).all()
    pairs+=session.exec(select(SystemMarketAvailability.item_name,SystemMarketAvailability.world).where(SystemMarketAvailability.cleared==False).distinct()).all()
    return sorted({name for name,_ in pairs}|{'tibia coin','gold token','silver token'}),sorted({world for _,world in pairs if world})

def latest(session,name=None,worlds=None,depth=1):
    require_community()
    rank=select(SharedMarketQuote.id.label('public_id'),func.row_number().over(partition_by=(MarketObservation.item_name,func.lower(MarketObservation.world)),order_by=(MarketObservation.observed_at.desc(),SharedMarketQuote.id.desc())).label('rank')).join(MarketObservation,MarketObservation.id==SharedMarketQuote.observation_id).where(MarketObservation.cleared==False)
    if name:rank=rank.where(MarketObservation.item_name==name)
    if worlds:rank=rank.where(func.lower(MarketObservation.world).in_([w.strip().lower()for w in worlds]))
    rank=rank.where(SharedMarketQuote.id.not_in(blocked_ids(session,'community'))).subquery()
    rows=session.exec(base(session).join(rank,rank.c.public_id==SharedMarketQuote.id).where(rank.c.rank<=depth)).all()
    merged=[quote(r,s)for r,s in rows]+system_feed.latest(session,name,worlds,depth)
    grouped={}
    for row in sorted(merged,key=system_feed.order,reverse=True):
        key=(row['item_name'],row['world'].casefold())
        group=grouped.setdefault(key,[])
        if len(group)<depth:group.append(row)
    return [row for group in grouped.values()for row in group]

def history(session,name,world,worlds,start,end,offset,limit):
    query=base(session).where(MarketObservation.observed_at>=start,MarketObservation.observed_at<=end)
    if name:query=query.where(MarketObservation.item_name==name)
    if world:query=query.where(func.lower(MarketObservation.world)==world.strip().lower())
    if worlds:query=query.where(func.lower(MarketObservation.world).in_([w.strip().lower()for w in worlds]))
    total=session.exec(select(func.count()).select_from(query.subquery())).one()
    rows=session.exec(query.order_by(MarketObservation.observed_at.desc(),SharedMarketQuote.id.desc()).limit(offset+limit)).all()
    system_query=system_feed.query(name,world,worlds,start,end,session=session)
    total+=session.exec(select(func.count()).select_from(system_query.subquery())).one()
    from app.models import SystemMarketQuote
    system_rows=session.exec(system_query.order_by(SystemMarketQuote.observed_at.desc(),SystemMarketQuote.id.desc()).limit(offset+limit)).all()
    merged=sorted([quote(r,s)for r,s in rows]+[system_feed.quote(r)for r in system_rows],key=system_feed.order,reverse=True)
    return merged[offset:offset+limit],total
