from datetime import datetime,timezone,timedelta
from typing import Literal,Annotated
from fastapi import APIRouter,Depends,HTTPException,Request
from pydantic import Field,StrictStr,StrictBool,model_validator,field_validator
from sqlmodel import Session,select
from app.database import get_session,begin_character_write
from app.api.market_captures import StrictModel,Money,Evidence,Preview,Batch,digest
from app.api.market import asset_key,utc
from app.api.online import require_admin
from app.models import SystemMarketAvailability,SystemMarketQuote
from app.services.market_capture_targets import resolve_item
from app.services.market_capture import integer
from app.services.market_collectors import allowed_collector
from app.services.market_availability import record_snapshot

router=APIRouter(tags=['market availability'])


class AvailabilityCapture(StrictModel):
    name:StrictStr=Field(min_length=2,max_length=200)
    buy_offer:Money|None
    sell_offer:Money|None
    status:Literal['no_offers']
    empty_sides:list[Literal['buy_offer','sell_offer']]=Field(min_length=1,max_length=2)
    warnings:list[Annotated[StrictStr,Field(max_length=400)]]=Field(max_length=10)
    evidence:dict[Literal['buy_offer','sell_offer'],Evidence]
    requires_confirmation:StrictBool
    scope:Literal['visible_offers_only']
    source_file:StrictStr=Field(min_length=1,max_length=255)
    source_sha256:str=Field(pattern=r'^[0-9a-f]{64}$')
    observed_at:datetime
    timestamp_source:Literal['filename_assumed_timezone']
    @field_validator('name')
    @classmethod
    def known(cls,value):
        name=resolve_item(value)
        if name is None:raise ValueError('Item fora do catálogo.')
        return name
    @model_validator(mode='after')
    def valid(self):
        if self.requires_confirmation is not True:raise ValueError('Prévia incompatível.')
        empty=set(self.empty_sides)
        if len(empty)!=len(self.empty_sides):raise ValueError('Lados repetidos.')
        if self.observed_at.tzinfo is None or utc(self.observed_at)>datetime.now(timezone.utc)+timedelta(minutes=5):raise ValueError('Confira horário e fuso.')
        if '/'in self.source_file or '\\'in self.source_file:raise ValueError('Use somente o nome do arquivo.')
        if set(self.evidence)!={'buy_offer','sell_offer'}-empty:raise ValueError('Evidências incompatíveis com os lados vazios.')
        for side in ('buy_offer','sell_offer'):
            if side in empty:
                if getattr(self,side)is not None:raise ValueError('Ausência de oferta não é preço zero.')
            elif integer(self.evidence[side].text)!=getattr(self,side):raise ValueError('O preço difere da célula reconhecida.')
        return self


class AvailabilityPreview(Preview):
    captures:list[AvailabilityCapture]=Field(min_length=1,max_length=25)


class AvailabilityBatch(Batch):
    preview:AvailabilityPreview


@router.post('/market/collector/availability')
def ingest(body:AvailabilityBatch,request:Request,session:Session=Depends(get_session)):
    if not body.confirmed or body.shared is False:raise HTTPException(422,'Confirme a observação comunitária.')
    begin_character_write(session);collector=allowed_collector(request,session,body.preview.world);entries=[]
    for capture in body.preview.captures:
        fingerprint=digest([capture.source_sha256])
        payload_hash=digest([asset_key(capture.name),body.preview.world.casefold(),capture.buy_offer,capture.sell_offer,utc(capture.observed_at).isoformat()])
        if session.exec(select(SystemMarketQuote).where(SystemMarketQuote.fingerprint==fingerprint)).first():raise HTTPException(409,'Imagem já registrada como cotação completa.')
        old=session.exec(select(SystemMarketAvailability).where(SystemMarketAvailability.fingerprint==fingerprint)).first()
        if old is None and(capture.buy_offer is not None or capture.sell_offer is not None):
            from app.api.market import QuoteInput
            from app.services.market_quote_review import review_system_quote
            draft=QuoteInput(name=capture.name,world=body.preview.world,buy_offer=capture.buy_offer,sell_offer=capture.sell_offer,observed_at=capture.observed_at)
            review=review_system_quote(session,draft,asset_key(capture.name))
            if review['warnings']and not body.confirm_unusual:
                raise HTTPException(409,detail={'code':'capture_price_review_required','message':'Confira o preço do lado disponível.','items':[{'name':capture.name,'warnings':review['warnings']}]})
        row=record_snapshot(session,collector.id,capture,fingerprint,payload_hash,asset_key(capture.name),body.preview.world)
        session.flush();entries.append({'name':capture.name,'status':'previously_deleted'if row.cleared else'duplicate'if old else'imported'})
    session.commit();return {'items':entries,'source':'system_capture'}


@router.delete('/admin/market/availability/{record_id}')
def withdraw(record_id:int,request:Request,session:Session=Depends(get_session)):
    require_admin(request);begin_character_write(session)
    row=session.get(SystemMarketAvailability,record_id)
    if row is None:raise HTTPException(404,'Observação não encontrada.')
    row.cleared=True;session.add(row);session.commit();return {'withdrawn':True}
