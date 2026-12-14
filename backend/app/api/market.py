from datetime import datetime,timezone,timedelta
from typing import Annotated,Literal
from pydantic import BaseModel,Field,StrictInt,StrictBool,model_validator
from fastapi import APIRouter,Depends,Query,HTTPException
from sqlmodel import Session,select,func
from app.database import get_session,begin_character_write
from app.models import Character,MarketObservation,ItemMarketPrice,MarketCaptureReceipt
from app.services.item_market import canonical_item_name
from app.services import community_market as community
from app.services.market_quote_review import review_quote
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
    shared:StrictBool|None=None
    confirm_unusual:StrictBool=False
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
@router.post('/observations/check')
def check_quote(character_id:int,payload:QuoteInput,observation_id:int|None=Query(default=None,ge=1),session:Session=Depends(get_session)):
    character=require_character(session,character_id)
    original=session.get(MarketObservation,observation_id) if observation_id else None
    if observation_id and (original is None or original.character_id!=character_id):raise HTTPException(404,'Cotação não encontrada.')
    return review_quote(session,character,payload,asset_key(payload.name),original)

def require_price_review(session,character,payload,original=None):
    review=review_quote(session,character,payload,asset_key(payload.name),original)
    if review['warnings'] and not payload.confirm_unusual:
        raise HTTPException(409,'Preço atípico em relação às cotações recentes deste item e mundo. Confira os valores e confirme a diferença antes de salvar.')

@router.post('/observations')
def save_quote(character_id:int,payload:QuoteInput,session:Session=Depends(get_session)):
    begin_character_write(session);character=require_character(session,character_id)
    require_price_review(session,character,payload)
    row=MarketObservation(character_id=character_id,item_name=asset_key(payload.name),display_name='Tibia Coin'if asset_key(payload.name)=='tibia coin'else' '.join(payload.name.split()),world=' '.join(payload.world.split()),buy_offer=payload.buy_offer,sell_offer=payload.sell_offer,reference_price=payload.reference_price,observed_at=utc(payload.observed_at))
    session.add(row);session.flush();community.sharing(session,row,character,payload.shared);session.commit();session.refresh(row);return community.personal_rows(session,[row])[0]
@router.get('/observations')
def quote_history(character_id:int,name:str=Query(default='',max_length=200),world:str=Query(default='',max_length=100),days:int=Query(default=30,ge=1,le=1825),worlds:list[str]=Query(default=[]),since:datetime|None=None,until:datetime|None=None,offset:int=Query(default=0,ge=0),limit:int=Query(default=200,ge=1,le=1000),session:Session=Depends(get_session),scope:Literal['personal','community']='personal'):
    character=require_character(session,character_id)
    end=utc(until)if until else datetime.now(timezone.utc)
    start=utc(since)if since else end-timedelta(days=days)
    if since and since.tzinfo is None or until and until.tzinfo is None or start>end:raise HTTPException(422,'Confira datas e fusos do período.')
    query=select(MarketObservation).where(MarketObservation.character_id==character_id,MarketObservation.observed_at>=start,MarketObservation.observed_at<=end)
    if len(worlds)>100 or any(len(w)>100 for w in worlds):raise HTTPException(422,'Seleção de mundos inválida.')
    if scope=='community':
        rows,total=community.history(session,asset_key(name)if name else None,world,worlds,start,end,offset,limit)
        assets,available=community.metadata(session)
        return {'items':rows,'total':total,'offset':offset,'limit':limit,'assets':assets,'worlds':sorted(set(available)|({character.world}if character.world else set())),'character_world':character.world,'legacy_prices':[],'since':start,'until':end,'scope':scope}
    if worlds:query=query.where(func.lower(MarketObservation.world).in_([w.strip().lower()for w in worlds]))
    if name:query=query.where(MarketObservation.item_name==asset_key(name))
    if world:query=query.where(func.lower(MarketObservation.world)==world.strip().lower())
    total=session.exec(select(func.count()).select_from(query.subquery())).one()
    rows=session.exec(query.order_by(MarketObservation.observed_at.desc(),MarketObservation.id.desc()).offset(offset).limit(limit)).all()
    assets=session.exec(select(MarketObservation.item_name).where(MarketObservation.character_id==character_id).distinct()).all()
    worlds=session.exec(select(MarketObservation.world).where(MarketObservation.character_id==character_id,MarketObservation.world.is_not(None)).distinct()).all()
    legacy=session.exec(select(ItemMarketPrice).where(ItemMarketPrice.character_id==character_id)).all()
    return {'items':community.personal_rows(session,rows),'total':total,'offset':offset,'limit':limit,'assets':sorted(set(assets)|{r.item_name for r in legacy}|{'tibia coin'}),'worlds':sorted(set(worlds)|({character.world}if character.world else set())),'character_world':character.world,'legacy_prices':[{'name':r.item_name,'price':r.unit_price,'updated_at':r.updated_at}for r in legacy],'since':start,'until':end}

@router.get('/assets')
def market_assets(character_id:int,q:str=Query(default='',max_length=120),session:Session=Depends(get_session),scope:Literal['personal','community']='personal'):
    require_character(session,character_id)
    from app.services.item_catalog import search_catalog
    catalog=search_catalog(session,q,limit=20)['items']
    needle=asset_key(q)
    names={asset_key(r['name']):r['name'] for r in catalog}
    for anchor in ('Tibia Coin','Gold Token','Silver Token'):
        if not q or needle in asset_key(anchor):names[asset_key(anchor)]=anchor
    own=session.exec(select(MarketObservation.item_name,MarketObservation.display_name).where(MarketObservation.character_id==character_id).distinct()).all()
    if scope=='community':
        shared_assets,_=community.metadata(session)
        own=[(key,key)for key in shared_assets]
    for key,name in own:
        if not needle or needle in key:names[key]=name
    return {'items':[{'name':name,'key':key} for key,name in sorted(names.items(),key=lambda x:(not x[0].startswith(needle),x[0]))][:24]}

@router.get('/imbuement-prices')
def imbuement_prices(character_id:int,world:str=Query(min_length=2,max_length=40,pattern=r'^[A-Za-z]+$'),session:Session=Depends(get_session)):
    require_character(session,character_id)
    from app.services.market_capture_targets import item_key,SCROLLS
    from app.services.item_relevance import _IMBUEMENT_GROUPS
    names={item_key(n)for values in _IMBUEMENT_GROUPS.values()for n in values}|{item_key(n)for n in SCROLLS}|{'gold token'}
    from app.services.market_availability import latest,simulation_references
    rows=list(simulation_references(community.latest(session,worlds=[world]),latest(session,[world])))
    return {'world':world.capitalize(),'items':[r for r in rows if r['item_name']in names],'reference_only':True,'price_side':'sell_offer'}


@router.get('/latest')
def latest_quotes(character_id:int,name:str=Query(min_length=1,max_length=200),session:Session=Depends(get_session),scope:Literal['personal','community']='personal'):
    require_character(session,character_id)
    if scope=='community':return {'items':community.latest(session,asset_key(name))}
    ranked=select(MarketObservation.id.label('id'),func.row_number().over(partition_by=func.lower(MarketObservation.world),order_by=(MarketObservation.observed_at.desc(),MarketObservation.id.desc())).label('rank')).where(MarketObservation.character_id==character_id,MarketObservation.item_name==asset_key(name)).subquery()
    rows=session.exec(select(MarketObservation).join(ranked,MarketObservation.id==ranked.c.id).where(ranked.c.rank==1).order_by(MarketObservation.world)).all()
    return {'items':community.personal_rows(session,rows)}

@router.put('/observations/{observation_id}')
def edit_quote(character_id:int,observation_id:int,payload:QuoteInput,session:Session=Depends(get_session)):
    begin_character_write(session);character=require_character(session,character_id)
    row=session.get(MarketObservation,observation_id)
    if row is None or row.character_id!=character_id:raise HTTPException(404,'Cotação não encontrada.')
    require_price_review(session,character,payload,row)
    row.item_name=asset_key(payload.name);row.display_name='Tibia Coin' if row.item_name=='tibia coin' else ' '.join(payload.name.split())
    row.cleared=False;row.source='manual';row.world=' '.join(payload.world.split());row.buy_offer=payload.buy_offer;row.sell_offer=payload.sell_offer;row.reference_price=payload.reference_price;row.observed_at=utc(payload.observed_at)
    session.add(row);session.flush();community.sharing(session,row,character,payload.shared);session.commit();session.refresh(row);return community.personal_rows(session,[row])[0]

@router.delete('/observations/{observation_id}')
def delete_quote(character_id:int,observation_id:int,session:Session=Depends(get_session)):
    begin_character_write(session);character=require_character(session,character_id)
    row=session.get(MarketObservation,observation_id)
    if row is None or row.character_id!=character_id:raise HTTPException(404,'Cotação não encontrada.')
    for receipt in session.exec(select(MarketCaptureReceipt).where(MarketCaptureReceipt.observation_id==row.id)):
        receipt.observation_id=None;session.add(receipt)
    session.flush()
    community.sharing(session,row,character,False,remove=True);session.delete(row);session.commit();return {'deleted':True}

@router.get('/benchmarks')
def market_benchmarks(character_id:int,session:Session=Depends(get_session),scope:Literal['personal','community']='personal'):
    require_character(session,character_id)
    if scope=='community':
        from app.services.market_availability import latest,merge_quotes
        snapshots=latest(session)
        return {'assets':[{'name':name,'items':merge_quotes(community.latest(session,asset_key(name)),[r for r in snapshots if r['item_name']==asset_key(name)])}for name in ('Tibia Coin','Gold Token','Silver Token')]}
    return {'assets':[{'name':name,'items':latest_quotes(character_id,name,session,scope)['items']}for name in ('Tibia Coin','Gold Token','Silver Token')]}

@router.get('/insights')
def market_insights(character_id:int,worlds:list[str]=Query(default=[]),max_age_hours:int=Query(default=24,ge=0,le=720),session:Session=Depends(get_session),scope:Literal['personal','community']='personal'):
    require_character(session,character_id)
    if len(worlds)>100 or any(len(w)>100 for w in worlds):raise HTTPException(422,'Seleção de mundos inválida.')
    if scope=='community':
        from app.services.market_insights import analyze
        from app.services.market_availability import latest,signals,merge_quotes
        snapshots=latest(session,worlds);quotes=community.latest(session,worlds=worlds,depth=2)
        result=analyze([*quotes,*[r for r in snapshots if r['availability_state']!='available']],max_age_hours=max_age_hours)
        result['liquidity_signals']=signals(merge_quotes(quotes,snapshots),max_age_hours)
        return result
    query=select(MarketObservation.id.label('id'),func.row_number().over(partition_by=(MarketObservation.item_name,func.lower(MarketObservation.world)),order_by=(MarketObservation.observed_at.desc(),MarketObservation.id.desc())).label('rank')).where(MarketObservation.character_id==character_id)
    if worlds:query=query.where(func.lower(MarketObservation.world).in_([w.strip().lower()for w in worlds]))
    ranked=query.subquery()
    rows=session.exec(select(MarketObservation).join(ranked,MarketObservation.id==ranked.c.id).where(ranked.c.rank<=2)).all()
    from app.services.market_insights import analyze
    return analyze([{**r.model_dump(),'observed_at':utc(r.observed_at).isoformat()}for r in rows],max_age_hours=max_age_hours)

class SharingInput(BaseModel):
    shared:StrictBool

@router.put('/observations/{observation_id}/sharing')
def share_quote(character_id:int,observation_id:int,payload:SharingInput,session:Session=Depends(get_session)):
    begin_character_write(session);character=require_character(session,character_id)
    row=session.get(MarketObservation,observation_id)
    if row is None or row.character_id!=character_id:raise HTTPException(404,'Cotação não encontrada.')
    if community.automatic_sharing() and not payload.shared:raise HTTPException(409,'As cotações de compra e venda são comunitárias por configuração do sistema. Para remover um registro incorreto, edite ou exclua a cotação.')
    community.sharing(session,row,character,payload.shared);session.commit()
    return community.personal_rows(session,[row])[0]


@router.get('/policy')
def market_policy(character_id:int,session:Session=Depends(get_session)):
    require_character(session,character_id)
    return {'automatic_sharing':community.automatic_sharing()}
