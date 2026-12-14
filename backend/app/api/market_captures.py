"""Authenticated, atomic ingestion of the local capture reader's JSON preview."""
import hashlib
import json
from datetime import datetime, timezone
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr, StrictFloat, model_validator, field_validator
from sqlmodel import Session, select
from app.database import get_session, begin_character_write
from app.models import Character, MarketObservation, MarketCaptureReceipt
from app.api.market import QuoteInput, asset_key, utc
from app.services.market_capture import integer
from app.services.market_capture_targets import resolve_item
from app.services.market_quote_review import review_quote
from app.services import community_market as community

router=APIRouter(prefix='/characters/{character_id}/market/captures',tags=['market captures'])
Money=Annotated[StrictInt,Field(gt=0,le=1_000_000_000_000)]


class StrictModel(BaseModel):
    model_config=ConfigDict(extra='forbid')


class Box(StrictModel):
    x: StrictFloat=Field(ge=0,le=1,allow_inf_nan=False)
    y: StrictFloat=Field(ge=0,le=1,allow_inf_nan=False)
    width: StrictFloat=Field(gt=0,le=1,allow_inf_nan=False)
    height: StrictFloat=Field(gt=0,le=1,allow_inf_nan=False)
    @model_validator(mode='after')
    def inside(self):
        if self.x+self.width>1.000001 or self.y+self.height>1.000001:raise ValueError('Célula fora da imagem.')
        return self


class Evidence(StrictModel):
    text: StrictStr=Field(min_length=1,max_length=32)
    ocr_score: StrictFloat=Field(ge=.8,le=1,allow_inf_nan=False)
    box: Box
    visible_rows_read: StrictInt=Field(ge=1,le=200)
    uncertain_rows: StrictInt=Field(ge=0,le=0)


class Capture(StrictModel):
    name: StrictStr=Field(min_length=2,max_length=200)
    buy_offer: Money
    sell_offer: Money
    status: Literal['read']
    warnings: list[Annotated[StrictStr,Field(max_length=400)]]=Field(max_length=10)
    evidence: dict[Literal['buy_offer','sell_offer'],Evidence]
    requires_confirmation: StrictBool
    scope: Literal['visible_offers_only']
    source_file: StrictStr=Field(min_length=1,max_length=255)
    source_sha256: StrictStr=Field(pattern=r'^[0-9a-f]{64}$')
    observed_at: datetime
    timestamp_source: Literal['filename_assumed_timezone']
    @field_validator('name')
    @classmethod
    def supported_name(cls,value):
        name=resolve_item(value)
        if name is None:raise ValueError('Item fora da lista de ativos, weekly tasks e imbuements habilitados para coleta.')
        return name

    @model_validator(mode='after')
    def verify(self):
        if not self.requires_confirmation:raise ValueError('Formato de prévia incompatível.')
        if '/'in self.source_file or '\\'in self.source_file:raise ValueError('Use somente o nome do arquivo.')
        if set(self.evidence)!={'buy_offer','sell_offer'}:raise ValueError('Falta evidência de compra ou venda.')
        for side,evidence in self.evidence.items():
            if integer(evidence.text)!=getattr(self,side):raise ValueError('Preço difere da célula lida.')
        return self


class Preview(StrictModel):
    format: Literal['tibia-market-capture-preview']
    version: StrictInt=Field(ge=1,le=1)
    preview_only: StrictBool
    world: StrictStr=Field(min_length=2,max_length=40,pattern=r'^[A-Za-z]+$')
    timezone: StrictStr=Field(min_length=1,max_length=80)
    generated_at: datetime
    captures: list[Capture]=Field(min_length=1,max_length=25)
    @model_validator(mode='after')
    def verify(self):
        if self.preview_only is not True:raise ValueError('Envie a prévia original do leitor.')
        if self.generated_at.tzinfo is None:raise ValueError('A geração deve incluir fuso horário.')
        from zoneinfo import ZoneInfo
        try:ZoneInfo(self.timezone)
        except Exception:raise ValueError('Fuso horário inválido.')
        return self


class Batch(StrictModel):
    preview: Preview
    confirmed: StrictBool=False
    confirm_unusual: StrictBool=False
    shared: StrictBool | None=None


def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def ingest(character_id,body,request,session,apply):
    if apply and body.confirmed is not True:raise HTTPException(422,'Confirme item, mundo, horário e preços com confirmed=true.')
    if apply:begin_character_write(session)
    character=session.get(Character,character_id)
    owner=request.state.owner_id
    if character is None or not owner or character.owner_id!=owner:raise HTTPException(404,'Personagem não encontrado.')
    plan=[];seen={};reviews=[]
    # Validate the entire batch before adding any row, so failures cannot partially import.
    for index,capture in enumerate(body.preview.captures):
        try:
            draft=QuoteInput(name=capture.name,world=body.preview.world,buy_offer=capture.buy_offer,
                sell_offer=capture.sell_offer,observed_at=capture.observed_at,
                shared=body.shared,confirm_unusual=body.confirm_unusual)
        except ValueError:
            raise HTTPException(422,f'Captura {index+1}: confira preços, data, fuso e ofertas cruzadas.')
        fingerprint=digest([owner,capture.source_sha256])
        payload_hash=digest([asset_key(draft.name),draft.world.casefold(),draft.buy_offer,draft.sell_offer,utc(draft.observed_at).isoformat()])
        record=session.exec(select(MarketCaptureReceipt).where(MarketCaptureReceipt.fingerprint==fingerprint,MarketCaptureReceipt.owner_id==owner)).first()
        entry={'index':index,'name':capture.name,'source_sha256':capture.source_sha256,'status':'ready','observation_id':None}
        if record:
            if record.payload_hash!=payload_hash:raise HTTPException(409,'A mesma captura já foi registrada com outros preços, mundo ou horário. Edite a cotação existente.')
            row=session.get(MarketObservation,record.observation_id)if record.observation_id else None
            entry.update(status='duplicate'if row else'previously_deleted',observation_id=record.observation_id if row else None)
        elif fingerprint in seen:
            previous=seen[fingerprint]
            if previous['payload_hash']!=payload_hash:raise HTTPException(409,'A mesma captura aparece com dados diferentes no lote.')
            entry.update(status='duplicate_in_batch',original_index=previous['entry']['index'])
        else:
            review=review_quote(session,character,draft,asset_key(draft.name))
            if review['warnings']:
                reviews.append({'index':index,'name':capture.name,'warnings':review['warnings']})
                if not body.confirm_unusual:entry['status']='needs_price_review'
        item={'entry':entry,'capture':capture,'draft':draft,'fingerprint':fingerprint,'payload_hash':payload_hash}
        if fingerprint not in seen:seen[fingerprint]=item
        plan.append(item)
    if apply and reviews and not body.confirm_unusual:
        raise HTTPException(409,detail={'code':'capture_price_review_required','message':'Confira as diferenças antes de confirmar preços atípicos. Nenhuma captura foi importada.','items':reviews})
    if apply:
        for item in plan:
            entry=item['entry']
            if entry['status']=='duplicate_in_batch':
                entry['observation_id']=plan[entry['original_index']]['entry']['observation_id'];continue
            if entry['status']!='ready':continue
            draft=item['draft']
            row=MarketObservation(character_id=character_id,item_name=asset_key(draft.name),display_name=draft.name,
                world=draft.world,buy_offer=draft.buy_offer,sell_offer=draft.sell_offer,
                observed_at=utc(draft.observed_at),source='market_capture')
            session.add(row);session.flush()
            community.sharing(session,row,character,body.shared)
            session.add(MarketCaptureReceipt(owner_id=owner,character_id=character_id,
                fingerprint=item['fingerprint'],source_sha256=item['capture'].source_sha256,
                payload_hash=item['payload_hash'],observation_id=row.id))
            session.flush()
            entry.update(status='imported',observation_id=row.id)
        session.commit()
    return {'applied':apply,'character_id':character_id,'world':body.preview.world,
            'imported':sum(i['entry']['status']=='imported'for i in plan),
            'duplicates':sum(i['entry']['status']in('duplicate','duplicate_in_batch','previously_deleted')for i in plan),
            'items':[item['entry']for item in plan],'price_reviews':reviews}


@router.post('/check')
def check(character_id:int,body:Batch,request:Request,session:Session=Depends(get_session)):
    return ingest(character_id,body,request,session,False)


@router.post('')
def apply(character_id:int,body:Batch,request:Request,session:Session=Depends(get_session)):
    return ingest(character_id,body,request,session,True)
