"""Admin-only collector activity. No raw logs, exact clocks or local identifiers."""
import json
from datetime import datetime,timezone,timedelta
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Request,Query,Response
from pydantic import BaseModel,ConfigDict,Field,StrictInt,StrictStr,field_validator,model_validator
from sqlmodel import Session,select
from app.database import get_session,begin_character_write
from app.models import CollectorRun,CollectorDiscard,SystemMarketQuote
from app.api.online import require_admin
from app.services.market_collectors import allowed_collector
from app.services.market_capture_targets import capture_items,resolve_item,item_key,ANCHORS,SCROLLS
from app.services.delivery_tasks import DELIVERY_TASKS
from app.services.item_relevance import _IMBUEMENT_GROUPS
from app.services.market_time import approximate,public_clock

router=APIRouter(tags=['collector monitor'])
Group=Literal['anchors','imbuement','weekly_task','scrolls','all']
ISSUES={'selection':'Seleção do item não confirmada','reading':'Leitura precisa de revisão','price':'Preço precisa de revisão','connection':'Envio pendente de conexão','storage':'Espaço insuficiente','interrupted':'Rodada interrompida','capture':'Consulta não concluída','authorization':'Verifique a autorização do coletor','unknown':'Consulte os detalhes no computador'}


def catalog():
    weekly={item_key(n)for n in DELIVERY_TASKS};imbue={item_key(n)for group in _IMBUEMENT_GROUPS.values()for n in group}
    return {item_key(n):{'name':n,'groups':(['anchors']if n in ANCHORS else[])+(['weekly_task']if item_key(n)in weekly else[])+(['imbuement']if item_key(n)in imbue or n in SCROLLS else[])+(['scrolls']if n in SCROLLS else[])}for n in set(capture_items().values())}


class ItemState(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name:StrictStr=Field(min_length=2,max_length=200)
    state:Literal['pending','captured','sent','duplicate','needs_review','failed','discarded','no_offers']
    issue:Literal['selection','reading','price','connection','storage','interrupted','capture','authorization','unknown']|None=None
    @field_validator('name')
    @classmethod
    def known(cls,value):
        name=resolve_item(value)
        if name is None:raise ValueError('Item fora do catálogo de coleta.')
        return name


class RunInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    run_key:StrictStr=Field(pattern=r'^[A-Za-z0-9_-]{8,80}$')
    world:StrictStr=Field(pattern=r'^[A-Za-z]{2,40}$')
    group:Group
    status:Literal['running','completed','partial','interrupted']
    sequence:StrictInt=Field(ge=1,le=10000000)
    items:list[ItemState]=Field(min_length=0,max_length=100)
    @model_validator(mode='after')
    def consistent(self):
        keys=[item_key(i.name)for i in self.items]
        if len(keys)!=len(set(keys)):raise ValueError('Itens repetidos na rodada.')
        data=catalog()
        if self.group!='all'and any(self.group not in data[k]['groups']for k in keys):raise ValueError('Item fora do grupo informado.')
        if self.status=='completed'and any(i.state not in ('sent','duplicate','no_offers')for i in self.items):raise ValueError('Existem itens ainda não enviados.')
        return self


def serialize(row,actions=()):
    by_name={a.item_name:a for a in actions}
    items=json.loads(row.items_json)
    for item in items:
        action=by_name.get(item['name'])
        item['discard_status']=action.status if action else None
        if action and action.status in ('applied','not_found'):
            item.update(state='discarded',issue=None)
        elif action and action.status=='already_sent':item.update(state='no_offers'if item['state']=='no_offers'else'sent',issue=None)
        item['can_discard']=item['state']in ('captured','needs_review','failed','no_offers')and action is None
    counts={s:sum(i['state']==s for i in items)for s in ('pending','captured','sent','duplicate','needs_review','failed','discarded','no_offers')}
    status='resolved'if counts['discarded']and not sum(counts[s]for s in ('pending','captured','needs_review','failed'))else row.status
    return {'id':row.id,'world':row.world,'group':row.group_name,'status':status,'counts':counts,'total':len(items),
        'items':[{**i,'issue_label':ISSUES.get(i.get('issue'))}for i in items],
        'started_at':approximate(row.started_at),'updated_at':approximate(row.updated_at),'timestamp_precision':'10_minutes'}


@router.post('/market/collector/runs')
def report(body:RunInput,request:Request,session:Session=Depends(get_session)):
    begin_character_write(session);collector=allowed_collector(request,session,body.world)
    row=session.exec(select(CollectorRun).where(CollectorRun.collector_id==collector.id,CollectorRun.run_key==body.run_key)).first()
    items=json.dumps([i.model_dump()for i in body.items],sort_keys=True)
    if row:
        if row.world.casefold()!=body.world.casefold()or row.group_name!=body.group:raise HTTPException(409,'O contexto da rodada não pode mudar.')
        if body.sequence<row.sequence:return {'saved':True,'stale':True}
        if body.sequence==row.sequence:
            if row.status!=body.status or row.items_json!=items:raise HTTPException(409,'Versão da rodada já recebida com outro conteúdo.')
            return {'saved':True,'duplicate':True}
        if row.status!='running'and body.status=='running':return {'saved':True,'stale':True}
        row.status=body.status;row.sequence=body.sequence;row.items_json=items;row.updated_at=approximate(datetime.now(timezone.utc))
    else:
        now=approximate(datetime.now(timezone.utc))
        row=CollectorRun(collector_id=collector.id,run_key=body.run_key,world=body.world.capitalize(),group_name=body.group,status=body.status,sequence=body.sequence,items_json=items,started_at=now,updated_at=now)
    session.add(row);session.commit();return {'saved':True}


@router.get('/admin/market/collector-monitor')
def monitor(request:Request,response:Response,world:str=Query('Deslumbra',pattern=r'^[A-Za-z]{2,40}$'),group:Group='all',state:Literal['all','fresh','stale','missing']='all',q:str=Query('',max_length=120),offset:int=Query(0,ge=0),session:Session=Depends(get_session)):
    require_admin(request)
    response.headers["Cache-Control"]="no-store"
    from sqlalchemy import func
    data=catalog();latest={}
    for key,stamp in session.exec(select(SystemMarketQuote.item_name,func.max(SystemMarketQuote.observed_at)).where(func.lower(SystemMarketQuote.world)==world.casefold(),SystemMarketQuote.cleared==False).group_by(SystemMarketQuote.item_name)):
        latest[key]=stamp
    cutoff=datetime.now(timezone.utc)-timedelta(hours=24)
    def label(key):
        stamp=latest.get(key)
        return 'missing'if stamp is None else'fresh'if approximate(stamp)>=cutoff else'stale'
    coverage=[]
    for name in ('all','anchors','imbuement','weekly_task','scrolls'):
        keys=[k for k,v in data.items()if name=='all'or name in v['groups']]
        coverage.append({'group':name,'total':len(keys),**{s:sum(label(k)==s for k in keys)for s in ('fresh','stale','missing')}})
    rows=[{'key':k,**v,'state':label(k),'last_seen':approximate(latest[k])if k in latest else None}for k,v in data.items()if(group=='all'or group in v['groups'])and(state=='all'or label(k)==state)and q.casefold()in v['name'].casefold()]
    rows.sort(key=lambda r:(r['state']!='missing',r['state']!='stale',r['last_seen']or datetime.min.replace(tzinfo=timezone.utc),r['name']))
    query=select(CollectorRun).where(func.lower(CollectorRun.world)==world.casefold())
    if group!='all':query=query.where(CollectorRun.group_name==group)
    runs=session.exec(query.order_by(CollectorRun.updated_at.desc(),CollectorRun.id.desc()).limit(20)).all()
    actions={}
    if runs:
        for action in session.exec(select(CollectorDiscard).where(CollectorDiscard.run_id.in_([r.id for r in runs]))):actions.setdefault(action.run_id,[]).append(action)
    return {'world':world.capitalize(),'coverage':coverage,'runs':[serialize(r,actions.get(r.id,[]))for r in runs],'items':rows[offset:offset+25],'total':len(rows),'offset':offset,'limit':25,'timestamp_precision':'10_minutes','freshness_hours':24,'checked_at':approximate(datetime.now(timezone.utc))}


class DiscardInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    names:list[StrictStr]=Field(min_length=1,max_length=100)


@router.post('/admin/market/collector-monitor/runs/{run_id}/discard')
def request_discard(run_id:int,body:DiscardInput,request:Request,response:Response,session:Session=Depends(get_session)):
    require_admin(request);begin_character_write(session)
    response.headers['Cache-Control']='no-store'
    row=session.get(CollectorRun,run_id)
    if row is None:raise HTTPException(404,'Rodada não encontrada.')
    names=[resolve_item(n)for n in body.names]
    if None in names or len(set(names))!=len(names):raise HTTPException(422,'Selecione itens válidos, sem repetições.')
    items={i['name']:i for i in json.loads(row.items_json)}
    existing={a.item_name:a for a in session.exec(select(CollectorDiscard).where(CollectorDiscard.run_id==row.id))}
    if any(n not in items or (n not in existing and items[n]['state']not in ('captured','needs_review','failed','no_offers'))for n in names):
        raise HTTPException(409,'A seleção mudou ou contém itens sem pendências. Atualize o monitor.')
    now=approximate(datetime.now(timezone.utc))
    for name in names:
        if name not in existing:session.add(CollectorDiscard(run_id=row.id,item_name=name,created_at=now,updated_at=now))
    session.commit()
    return {'requested':len(names),'message':'Descarte solicitado. O coletor aplicará a ação na próxima sincronização.'}


@router.get('/market/collector/discards')
def pending_discards(request:Request,response:Response,world:str=Query(...,pattern=r'^[A-Za-z]{2,40}$'),session:Session=Depends(get_session)):
    collector=allowed_collector(request,session,world);response.headers['Cache-Control']='no-store'
    rows=session.exec(select(CollectorDiscard,CollectorRun).join(CollectorRun,CollectorDiscard.run_id==CollectorRun.id).where(CollectorRun.collector_id==collector.id,CollectorRun.world.ilike(world),CollectorDiscard.status=='requested').order_by(CollectorDiscard.id).limit(100)).all()
    return {'commands':[{'id':a.id,'run_key':r.run_key,'name':a.item_name}for a,r in rows]}


class DiscardAck(BaseModel):
    model_config=ConfigDict(extra='forbid')
    world:StrictStr=Field(pattern=r'^[A-Za-z]{2,40}$')
    id:StrictInt=Field(gt=0)
    status:Literal['applied','not_found','already_sent']


@router.post('/market/collector/discards')
def acknowledge_discard(body:DiscardAck,request:Request,response:Response,session:Session=Depends(get_session)):
    begin_character_write(session);collector=allowed_collector(request,session,body.world);response.headers['Cache-Control']='no-store'
    action=session.get(CollectorDiscard,body.id)
    row=session.get(CollectorRun,action.run_id)if action else None
    if row is None or row.collector_id!=collector.id or row.world.casefold()!=body.world.casefold():raise HTTPException(404,'Solicitação não encontrada.')
    if action.status!='requested':
        if action.status!=body.status:raise HTTPException(409,'Solicitação já concluída com outro resultado.')
        return {'saved':True,'duplicate':True}
    action.status=body.status;action.updated_at=approximate(datetime.now(timezone.utc));session.add(action);session.commit()
    return {'saved':True}
