"""Community quote coverage and version-scoped moderation."""
import json
from datetime import datetime,timezone,timedelta
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Query,Request
from pydantic import BaseModel,Field,StrictInt,ConfigDict
from sqlmodel import Session,select,func
from app.database import get_session,begin_character_write
from app.models import MarketQuoteReport,MarketQuoteModeration
from app.api.market import require_character
from app.api.online import require_admin
from app.api.collector_monitor import catalog
from app.services import community_market as community,market_availability as availability
from app.services.market_quote_identity import identity,raw_quotes,policies,invalidate
from app.services.market_time import utc
router=APIRouter(tags=['market quality'])

class ReportInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    quote_id:StrictInt=Field(ge=-(2**63)+1,le=2**63-1)
    version:str=Field(pattern=r'^[a-f0-9]{64}$')
    reason:Literal['price','item','world','outdated','other']
    details:str=Field(default='',max_length=300)

class Resolution(BaseModel):
    model_config=ConfigDict(extra='forbid')
    decision:Literal['keep','exclude','close']
    revision:StrictInt=Field(ge=0)
    note:str=Field(min_length=3,max_length=300)

def lookup(session,qid):
    kind,_=identity(qid)
    return raw_quotes(session,[qid],kind).get(qid)if kind else None

def snapshot(row):
    return {k:v.isoformat()if isinstance(v,datetime)else v for k,v in row.items()if k in {'id','version','display_name','item_name','world','buy_offer','sell_offer','observed_at','source','availability_state','empty_buy','empty_sell','timestamp_precision','observed_window_end','recency_label'}}

def output(row):
    return {'id':row.id,'quote':json.loads(row.snapshot_json),'reason':row.reason,'details':row.details,'status':row.status,'revision':row.revision,'created_at':row.created_at,'resolved_at':row.resolved_at,'note':row.resolution_note}

@router.get('/characters/{character_id}/market/quality')
def coverage(character_id:int,world:str=Query(min_length=2,max_length=100),group:Literal['all','anchors','imbuement','weekly_task','scrolls']='all',state:Literal['all','recent','stale','missing']='all',offset:int=Query(0,ge=0),session:Session=Depends(get_session)):
    require_character(session,character_id);community.require_community()
    targets=catalog();targets={k:v for k,v in targets.items()if group=='all'or group in v['groups']}
    rows=availability.merge_quotes(community.latest(session,worlds=[world]),availability.latest(session,[world]))
    quotes={r['item_name']:r for r in rows};cutoff=datetime.now(timezone.utc)-timedelta(hours=24)
    counts={'recent':0,'stale':0,'missing':0,'buy':0,'sell':0,'no_offers':0};items=[]
    for key,target in sorted(targets.items(),key=lambda pair:pair[1]['name'].casefold()):
        row=quotes.get(key);status='missing'if row is None else'recent'if utc(row['observed_at'])>=cutoff else'stale'
        counts[status]+=1
        if status=='recent':
            counts['buy']+=int((row.get('buy_offer')or 0)>0);counts['sell']+=int((row.get('sell_offer')or 0)>0)
            counts['no_offers']+=int(row.get('availability_state')=='no_offers')
        if state=='all'or state==status:items.append({'name':target['name'],'state':status,'quote':snapshot(row)if row else None})
    return {'world':world,'target_total':len(targets),'counts':counts,'items':items[offset:offset+25],'total':len(items),'offset':offset,'limit':25,'recent_hours':24}

@router.post('/characters/{character_id}/market/reports')
def report(character_id:int,payload:ReportInput,request:Request,session:Session=Depends(get_session)):
    community.require_community();require_character(session,character_id);begin_character_write(session)
    owner=request.state.owner_id
    existing=session.exec(select(MarketQuoteReport).where(MarketQuoteReport.owner_id==owner,MarketQuoteReport.quote_id==payload.quote_id,MarketQuoteReport.quote_version==payload.version)).first()
    if existing:return output(existing)
    row=lookup(session,payload.quote_id)
    if row is None or policies(session).get((payload.quote_id,row['version']))=='exclude':raise HTTPException(404,'Cotação pública não encontrada.')
    if row['version']!=payload.version:raise HTTPException(409,'A cotação mudou. Atualize antes de reportar.')
    count=session.exec(select(func.count()).select_from(MarketQuoteReport).where(MarketQuoteReport.owner_id==owner,MarketQuoteReport.created_at>=datetime.now(timezone.utc)-timedelta(hours=24))).one()
    if count>=20:raise HTTPException(429,'Limite de 20 reportes por dia atingido.')
    result=MarketQuoteReport(owner_id=owner,quote_id=payload.quote_id,quote_version=payload.version,snapshot_json=json.dumps(snapshot(row)),reason=payload.reason,details=payload.details.strip())
    session.add(result);session.commit();session.refresh(result);return output(result)

@router.get('/admin/market/reports')
def reports(request:Request,status:Literal['all','pending','kept','excluded','closed']='pending',offset:int=Query(0,ge=0),session:Session=Depends(get_session)):
    require_admin(request)
    query=select(MarketQuoteReport)
    if status!='all':query=query.where(MarketQuoteReport.status==status)
    total=session.exec(select(func.count()).select_from(query.subquery())).one();items=[]
    for row in session.exec(query.order_by(MarketQuoteReport.created_at.desc(),MarketQuoteReport.id.desc()).offset(offset).limit(25)).all():
        current=lookup(session,row.quote_id)
        items.append({**output(row),'current':snapshot(current)if current else None,'changed':current is None or current['version']!=row.quote_version})
    return {'items':items,'total':total,'offset':offset,'limit':25}

@router.post('/admin/market/reports/{report_id}/resolve')
def resolve(report_id:int,payload:Resolution,request:Request,session:Session=Depends(get_session)):
    require_admin(request);begin_character_write(session);row=session.get(MarketQuoteReport,report_id)
    if row is None:raise HTTPException(404,'Reporte não encontrado.')
    if row.revision!=payload.revision:raise HTTPException(409,'Reporte já revisado. Atualize a lista.')
    current=lookup(session,row.quote_id);changed=current is None or current['version']!=row.quote_version
    if payload.decision!='close'and changed:raise HTTPException(409,'A cotação mudou ou foi removida. Encerre o reporte sem alterar o registro atual.')
    if payload.decision=='close'and not changed:raise HTTPException(422,'Selecione manter ou excluir a cotação atual.')
    note=payload.note.strip()
    if len(note)<3:raise HTTPException(422,'Descreva o motivo da decisão.')
    if payload.decision!='close':session.add(MarketQuoteModeration(quote_id=row.quote_id,quote_version=row.quote_version,decision=payload.decision,note=note,actor_id=request.state.owner_id))
    related=session.exec(select(MarketQuoteReport).where(MarketQuoteReport.quote_id==row.quote_id,MarketQuoteReport.quote_version==row.quote_version)).all()
    for other in related:
        other.status={'keep':'kept','exclude':'excluded','close':'closed'}[payload.decision];other.revision+=1;other.resolved_at=datetime.now(timezone.utc);other.resolution_note=note;other.resolved_by=request.state.owner_id;session.add(other)
    session.commit();invalidate(session);session.refresh(row);return output(row)
