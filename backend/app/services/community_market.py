from datetime import datetime,timezone
from fastapi import HTTPException
from sqlmodel import select,func
from app.models import MarketObservation,SharedMarketQuote
from app.services.online_auth import online_enabled

def require_community():
    if not online_enabled():raise HTTPException(400,'O compartilhamento de cotações está disponível no serviço online.')

def utc(value):return value.replace(tzinfo=timezone.utc)if value.tzinfo is None else value.astimezone(timezone.utc)

def sharing(session,row,character,value=None):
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
    return {'id':shared.id,'item_name':row.item_name,'display_name':row.display_name,'world':row.world,'buy_offer':row.buy_offer,'sell_offer':row.sell_offer,'reference_price':None,'cleared':False,'source':'community','author_name':shared.author_name,'observed_at':utc(row.observed_at),'created_at':utc(shared.shared_at),'shared':True}

def base():
    require_community()
    return select(MarketObservation,SharedMarketQuote).join(SharedMarketQuote,SharedMarketQuote.observation_id==MarketObservation.id).where(MarketObservation.cleared==False)

def metadata(session):
    pairs=session.exec(base()).all()
    return sorted({r.item_name for r,_ in pairs}|{'tibia coin','gold token','silver token'}),sorted({r.world for r,_ in pairs if r.world})

def latest(session,name=None,worlds=None,depth=1):
    require_community()
    rank=select(SharedMarketQuote.id.label('public_id'),func.row_number().over(partition_by=(MarketObservation.item_name,func.lower(MarketObservation.world)),order_by=(MarketObservation.observed_at.desc(),SharedMarketQuote.id.desc())).label('rank')).join(MarketObservation,MarketObservation.id==SharedMarketQuote.observation_id).where(MarketObservation.cleared==False)
    if name:rank=rank.where(MarketObservation.item_name==name)
    if worlds:rank=rank.where(func.lower(MarketObservation.world).in_([w.strip().lower()for w in worlds]))
    rank=rank.subquery()
    rows=session.exec(base().join(rank,rank.c.public_id==SharedMarketQuote.id).where(rank.c.rank<=depth)).all()
    return [quote(r,s)for r,s in rows]

def history(session,name,world,worlds,start,end,offset,limit):
    query=base().where(MarketObservation.observed_at>=start,MarketObservation.observed_at<=end)
    if name:query=query.where(MarketObservation.item_name==name)
    if world:query=query.where(func.lower(MarketObservation.world)==world.strip().lower())
    if worlds:query=query.where(func.lower(MarketObservation.world).in_([w.strip().lower()for w in worlds]))
    total=session.exec(select(func.count()).select_from(query.subquery())).one()
    rows=session.exec(query.order_by(MarketObservation.observed_at.desc(),SharedMarketQuote.id.desc()).offset(offset).limit(limit)).all()
    return [quote(r,s)for r,s in rows],total
