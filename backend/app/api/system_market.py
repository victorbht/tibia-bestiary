"""System-owned market ingestion. Collector credentials never grant player access."""
import hashlib
import json
import secrets
from datetime import datetime,timezone,timedelta
from typing import Annotated
from fastapi import APIRouter,Depends,HTTPException,Request
from pydantic import BaseModel,ConfigDict,Field,StrictInt,StrictStr,StrictBool,field_validator,model_validator
from sqlmodel import Session,select
from app.database import get_session,begin_character_write
from app.models import MarketCollector,SystemMarketQuote
from app.api.online import require_admin
from app.api.market_captures import Batch,digest
from app.api.market import QuoteInput,asset_key,utc
from app.services.market_collectors import allowed_collector,all_worlds,collector_worlds
from app.services.market_capture_targets import CATALOG_VERSION
from app.services.market_time import approximate
from app.services.market_quote_review import review_system_quote

router=APIRouter(tags=['system market'])


class CollectorScope(BaseModel):
    model_config=ConfigDict(extra='forbid')
    all_worlds:StrictBool=False
    worlds:list[Annotated[StrictStr,Field(pattern=r'^[A-Za-z]{2,40}$')]]=Field(default_factory=list,max_length=100)

    @model_validator(mode='after')
    def scope(self):
        if self.all_worlds and self.worlds:raise ValueError('Escolha todos os mundos ou uma lista específica.')
        if not self.all_worlds and not self.worlds:raise ValueError('Informe ao menos um mundo.')
        return self


class CollectorInput(CollectorScope):
    name:StrictStr=Field(min_length=2,max_length=80)
    expires_in_days:StrictInt=Field(default=30,ge=1,le=90)

    @field_validator('name')
    @classmethod
    def meaningful_name(cls,value):
        value=value.strip()
        if len(value)<2:raise ValueError('Informe o nome do coletor.')
        return value


def info(row):
    return {'id':row.id,'name':row.name,'worlds':[]if all_worlds(row)else json.loads(row.worlds_json),'all_worlds':all_worlds(row),'active':row.active,'expires_at':utc(row.expires_at)}


@router.post('/admin/market/collectors')
def create(body:CollectorInput,request:Request,session:Session=Depends(get_session)):
    require_admin(request);begin_character_write(session)
    token='mkt_'+secrets.token_urlsafe(32)
    row=MarketCollector(name=body.name.strip(),token_hash=hashlib.sha256(token.encode()).hexdigest(),
        worlds_json=json.dumps(['*']if body.all_worlds else sorted({w.capitalize()for w in body.worlds})),
        expires_at=datetime.now(timezone.utc)+timedelta(days=body.expires_in_days),created_by=request.state.owner_id)
    session.add(row);session.commit();session.refresh(row)
    return {**info(row),'token':token,'message':'Credencial exibida apenas nesta resposta. Guarde-a no computador coletor.'}


@router.get('/admin/market/collectors')
def collectors(request:Request,session:Session=Depends(get_session)):
    require_admin(request)
    return {'items':[info(row)for row in session.exec(select(MarketCollector).order_by(MarketCollector.id)).all()]}


@router.patch('/admin/market/collectors/{collector_id}')
def change_scope(collector_id:int,body:CollectorScope,request:Request,session:Session=Depends(get_session)):
    require_admin(request);begin_character_write(session)
    row=session.get(MarketCollector,collector_id)
    if row is None:raise HTTPException(404,'Coletor não encontrado.')
    row.worlds_json=json.dumps(['*']if body.all_worlds else sorted({w.capitalize()for w in body.worlds}))
    session.add(row);session.commit();session.refresh(row)
    return info(row)


@router.delete('/admin/market/collectors/{collector_id}')
def revoke(collector_id:int,request:Request,session:Session=Depends(get_session)):
    require_admin(request);begin_character_write(session)
    row=session.get(MarketCollector,collector_id)
    if row is None:raise HTTPException(404,'Coletor não encontrado.')
    row.active=False;session.add(row);session.commit()
    return {'revoked':True}


@router.delete('/admin/market/system-quotes/{quote_id}')
def withdraw(quote_id:int,request:Request,session:Session=Depends(get_session)):
    require_admin(request);begin_character_write(session)
    row=session.get(SystemMarketQuote,quote_id)
    if row is None:raise HTTPException(404,'Cotação não encontrada.')
    from app.models import SystemMarketAvailability
    snapshot=session.exec(select(SystemMarketAvailability).where(SystemMarketAvailability.fingerprint==row.fingerprint)).first()
    if snapshot:snapshot.cleared=True;session.add(snapshot)
    row.cleared=True;session.add(row);session.commit()
    return {'withdrawn':True}


def ingest(body,request,session,apply):
    if body.shared is False:raise HTTPException(422,'Cotações do sistema são sempre comunitárias.')
    if apply and body.confirmed is not True:raise HTTPException(422,'Confirme os dados com confirmed=true.')
    if apply:begin_character_write(session)
    collector=allowed_collector(request,session,body.preview.world)
    plan=[];seen={};reviews=[]
    for index,capture in enumerate(body.preview.captures):
        try:draft=QuoteInput(name=capture.name,world=body.preview.world,buy_offer=capture.buy_offer,sell_offer=capture.sell_offer,observed_at=capture.observed_at)
        except ValueError:raise HTTPException(422,f'Captura {index+1}: confira preços e horário.')
        fingerprint=digest([capture.source_sha256])
        payload_hash=digest([asset_key(draft.name),draft.world.casefold(),draft.buy_offer,draft.sell_offer,utc(draft.observed_at).isoformat()])
        old=session.exec(select(SystemMarketQuote).where(SystemMarketQuote.fingerprint==fingerprint)).first()
        entry={'index':index,'name':capture.name,'source_sha256':capture.source_sha256,'status':'ready','observation_id':None}
        if old:
            if old.payload_hash!=payload_hash:raise HTTPException(409,'A imagem já foi recebida com outro mundo, preço ou horário.')
            entry.update(status='previously_deleted'if old.cleared else'duplicate',observation_id=-old.id)
        elif fingerprint in seen:
            first=seen[fingerprint]
            if first['payload_hash']!=payload_hash:raise HTTPException(409,'Imagem repetida com dados diferentes.')
            entry.update(status='duplicate_in_batch',original_index=first['entry']['index'])
        else:
            review=review_system_quote(session,draft,asset_key(draft.name))
            if review['warnings']:
                reviews.append({'index':index,'name':capture.name,'warnings':review['warnings']})
                if not body.confirm_unusual:entry['status']='needs_price_review'
        item={'entry':entry,'draft':draft,'fingerprint':fingerprint,'payload_hash':payload_hash,'capture':capture}
        if fingerprint not in seen:seen[fingerprint]=item
        plan.append(item)
    if apply and reviews and not body.confirm_unusual:
        raise HTTPException(409,detail={'code':'capture_price_review_required','message':'Confira os preços atípicos. Nenhuma captura foi importada.','items':reviews})
    if apply:
        for item in plan:
            entry=item['entry']
            if entry['status']=='duplicate_in_batch':entry['observation_id']=plan[entry['original_index']]['entry']['observation_id'];continue
            if entry['status']!='ready':continue
            draft=item['draft']
            row=SystemMarketQuote(collector_id=collector.id,fingerprint=item['fingerprint'],source_sha256=item['capture'].source_sha256,
                payload_hash=item['payload_hash'],item_name=asset_key(draft.name),display_name=draft.name,world=draft.world.capitalize(),
                buy_offer=draft.buy_offer,sell_offer=draft.sell_offer,observed_at=approximate(draft.observed_at),created_at=approximate(datetime.now(timezone.utc)))
            from app.services.market_availability import record_snapshot
            record_snapshot(session,collector.id,item['capture'],item['fingerprint'],item['payload_hash'],asset_key(draft.name),draft.world)
            session.add(row);session.flush();entry.update(status='imported',observation_id=-row.id)
        session.commit()
    return {'applied':apply,'source':'system_capture','world':body.preview.world,
        'imported':sum(i['entry']['status']=='imported'for i in plan),
        'duplicates':sum(i['entry']['status']in('duplicate','duplicate_in_batch','previously_deleted')for i in plan),
        'items':[i['entry']for i in plan],'price_reviews':reviews}


@router.post('/market/captures/check')
def check(body:Batch,request:Request,session:Session=Depends(get_session)):return ingest(body,request,session,False)


@router.post('/market/captures')
def apply(body:Batch,request:Request,session:Session=Depends(get_session)):return ingest(body,request,session,True)


@router.get('/market/collector')
def collector_status(request:Request,session:Session=Depends(get_session)):
    row=session.get(MarketCollector,getattr(request.state,'collector_id',None))
    if row is None or not row.active or utc(row.expires_at)<=datetime.now(timezone.utc):raise HTTPException(401,'Credencial expirada ou revogada.')
    return {'name':row.name,'worlds':collector_worlds(row),'all_worlds':all_worlds(row),'expires_at':utc(row.expires_at),'timestamp_precision_seconds':600,'source':'system_capture','run_reporting_version':1,'discard_commands_version':1,'availability_reporting_version':1,'capture_catalog_version':CATALOG_VERSION,'capture_item_groups':['anchors','weekly_task','imbuement','scrolls']}
