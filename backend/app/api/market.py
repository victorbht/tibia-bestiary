from datetime import datetime,timezone,timedelta
from typing import Annotated
from pydantic import BaseModel,Field,StrictInt,model_validator
from fastapi import APIRouter,Depends,Query,HTTPException
from sqlmodel import Session,select,func
from app.database import get_session,begin_character_write
from app.models import Character,MarketObservation,ItemMarketPrice
from app.services.item_market import canonical_item_name
router=APIRouter(prefix='/characters/{character_id}/market',tags=['market'])
Money=Annotated[StrictInt,Field(ge=0,le=1_000_000_000_000)]
def utc(value):return value.replace(tzinfo=timezone.utc)if value.tzinfo is None else value.astimezone(timezone.utc)
def asset_key(name):
    key=canonical_item_name(name)
    return 'tibia coin'if key in ('tc','tibia coins','tibia coin')else key
class QuoteInput(BaseModel):
    name:str=Field(min_length=1,max_length=200)
    world:str=Field(min_length=2,max_length=100,pattern=r'^[A-Za-z][A-Za-z -]+$')
    buy_offer:Money|None=None
    sell_offer:Money|None=None
    reference_price:Money|None=None
    observed_at:datetime
    @model_validator(mode='after')
    def valid(self):
        if not self.name.strip()or not self.world.strip():raise ValueError('Informe item e mundo.')
        if self.observed_at.tzinfo is None:raise ValueError('Data deve incluir fuso horário.')
        if utc(self.observed_at)>datetime.now(timezone.utc)+timedelta(minutes=5):raise ValueError('Cotação não pode estar no futuro.')
        if self.buy_offer is None and self.sell_offer is None and self.reference_price is None:raise ValueError('Informe ao menos um valor.')
        if self.buy_offer is not None and self.sell_offer is not None and self.buy_offer>self.sell_offer:raise ValueError('Oferta de compra não pode ser maior que a de venda: no Tibia, essas ofertas seriam executadas automaticamente.')
        if asset_key(self.name)=='tibia coin'and (self.reference_price is not None or self.buy_offer is None and self.sell_offer is None):raise ValueError('Para TC, registre ofertas de compra e/ou venda em gp por TC.')
        return self

def require_character(session,cid):
    character=session.get(Character,cid)
    if character is None:raise HTTPException(404,'Personagem não encontrado.')
    return character
@router.post('/observations',response_model=MarketObservation)
def save_quote(character_id:int,payload:QuoteInput,session:Session=Depends(get_session)):
    begin_character_write(session);require_character(session,character_id)
    row=MarketObservation(character_id=character_id,item_name=asset_key(payload.name),display_name='Tibia Coin'if asset_key(payload.name)=='tibia coin'else' '.join(payload.name.split()),world=' '.join(payload.world.split()),buy_offer=payload.buy_offer,sell_offer=payload.sell_offer,reference_price=payload.reference_price,observed_at=utc(payload.observed_at))
    session.add(row);session.commit();session.refresh(row);row.observed_at=utc(row.observed_at);row.created_at=utc(row.created_at);return row
@router.get('/observations')
def quote_history(character_id:int,name:str=Query(default='',max_length=200),world:str=Query(default='',max_length=100),days:int=Query(default=30,ge=1,le=1825),worlds:list[str]=Query(default=[]),since:datetime|None=None,until:datetime|None=None,offset:int=Query(default=0,ge=0),limit:int=Query(default=200,ge=1,le=1000),session:Session=Depends(get_session)):
    character=require_character(session,character_id)
    end=utc(until)if until else datetime.now(timezone.utc)
    start=utc(since)if since else end-timedelta(days=days)
    if since and since.tzinfo is None or until and until.tzinfo is None or start>end:raise HTTPException(422,'Confira datas e fusos do período.')
    query=select(MarketObservation).where(MarketObservation.character_id==character_id,MarketObservation.observed_at>=start,MarketObservation.observed_at<=end)
    if len(worlds)>100 or any(len(w)>100 for w in worlds):raise HTTPException(422,'Seleção de mundos inválida.')
    if worlds:query=query.where(func.lower(MarketObservation.world).in_([w.strip().lower()for w in worlds]))
    if name:query=query.where(MarketObservation.item_name==asset_key(name))
    if world:query=query.where(func.lower(MarketObservation.world)==world.strip().lower())
    total=session.exec(select(func.count()).select_from(query.subquery())).one()
    rows=session.exec(query.order_by(MarketObservation.observed_at.desc(),MarketObservation.id.desc()).offset(offset).limit(limit)).all()
    assets=session.exec(select(MarketObservation.item_name).where(MarketObservation.character_id==character_id).distinct()).all()
    worlds=session.exec(select(MarketObservation.world).where(MarketObservation.character_id==character_id,MarketObservation.world.is_not(None)).distinct()).all()
    legacy=session.exec(select(ItemMarketPrice).where(ItemMarketPrice.character_id==character_id)).all()
    return {'items':[{**r.model_dump(),'observed_at':utc(r.observed_at),'created_at':utc(r.created_at)}for r in rows],'total':total,'offset':offset,'limit':limit,'assets':sorted(set(assets)|{r.item_name for r in legacy}|{'tibia coin'}),'worlds':sorted(set(worlds)|({character.world}if character.world else set())),'character_world':character.world,'legacy_prices':[{'name':r.item_name,'price':r.unit_price,'updated_at':r.updated_at}for r in legacy],'since':start,'until':end}

@router.get('/assets')
def market_assets(character_id:int,q:str=Query(default='',max_length=120),session:Session=Depends(get_session)):
    require_character(session,character_id)
    from app.services.item_catalog import search_catalog
    catalog=search_catalog(session,q,limit=20)['items']
    needle=asset_key(q)
    names={asset_key(r['name']):r['name'] for r in catalog}
    for anchor in ('Tibia Coin','Gold Token','Silver Token'):
        if not q or needle in asset_key(anchor):names[asset_key(anchor)]=anchor
    own=session.exec(select(MarketObservation.item_name,MarketObservation.display_name).where(MarketObservation.character_id==character_id).distinct()).all()
    for key,name in own:
        if not needle or needle in key:names[key]=name
    return {'items':[{'name':name,'key':key} for key,name in sorted(names.items(),key=lambda x:(not x[0].startswith(needle),x[0]))][:24]}

@router.get('/latest')
def latest_quotes(character_id:int,name:str=Query(min_length=1,max_length=200),session:Session=Depends(get_session)):
    require_character(session,character_id)
    ranked=select(MarketObservation.id.label('id'),func.row_number().over(partition_by=func.lower(MarketObservation.world),order_by=(MarketObservation.observed_at.desc(),MarketObservation.id.desc())).label('rank')).where(MarketObservation.character_id==character_id,MarketObservation.item_name==asset_key(name)).subquery()
    rows=session.exec(select(MarketObservation).join(ranked,MarketObservation.id==ranked.c.id).where(ranked.c.rank==1).order_by(MarketObservation.world)).all()
    return {'items':[{**r.model_dump(),'observed_at':utc(r.observed_at),'created_at':utc(r.created_at)} for r in rows]}

@router.put('/observations/{observation_id}',response_model=MarketObservation)
def edit_quote(character_id:int,observation_id:int,payload:QuoteInput,session:Session=Depends(get_session)):
    begin_character_write(session);require_character(session,character_id)
    row=session.get(MarketObservation,observation_id)
    if row is None or row.character_id!=character_id:raise HTTPException(404,'Cotação não encontrada.')
    row.item_name=asset_key(payload.name);row.display_name='Tibia Coin' if row.item_name=='tibia coin' else ' '.join(payload.name.split())
    row.cleared=False;row.source='manual';row.world=' '.join(payload.world.split());row.buy_offer=payload.buy_offer;row.sell_offer=payload.sell_offer;row.reference_price=payload.reference_price;row.observed_at=utc(payload.observed_at)
    session.add(row);session.commit();session.refresh(row);row.observed_at=utc(row.observed_at);row.created_at=utc(row.created_at);return row

@router.delete('/observations/{observation_id}')
def delete_quote(character_id:int,observation_id:int,session:Session=Depends(get_session)):
    begin_character_write(session);require_character(session,character_id)
    row=session.get(MarketObservation,observation_id)
    if row is None or row.character_id!=character_id:raise HTTPException(404,'Cotação não encontrada.')
    session.delete(row);session.commit();return {'deleted':True}

@router.get('/benchmarks')
def market_benchmarks(character_id:int,session:Session=Depends(get_session)):
    require_character(session,character_id)
    return {'assets':[{'name':name,'items':latest_quotes(character_id,name,session)['items']}for name in ('Tibia Coin','Gold Token','Silver Token')]}

@router.get('/insights')
def market_insights(character_id:int,worlds:list[str]=Query(default=[]),max_age_hours:int=Query(default=24,ge=0,le=720),session:Session=Depends(get_session)):
    require_character(session,character_id)
    if len(worlds)>100 or any(len(w)>100 for w in worlds):raise HTTPException(422,'Seleção de mundos inválida.')
    query=select(MarketObservation.id.label('id'),func.row_number().over(partition_by=(MarketObservation.item_name,func.lower(MarketObservation.world)),order_by=(MarketObservation.observed_at.desc(),MarketObservation.id.desc())).label('rank')).where(MarketObservation.character_id==character_id)
    if worlds:query=query.where(func.lower(MarketObservation.world).in_([w.strip().lower()for w in worlds]))
    ranked=query.subquery()
    rows=session.exec(select(MarketObservation).join(ranked,MarketObservation.id==ranked.c.id).where(ranked.c.rank<=2)).all()
    from app.services.market_insights import analyze
    return analyze([{**r.model_dump(),'observed_at':utc(r.observed_at).isoformat()}for r in rows],max_age_hours=max_age_hours)
