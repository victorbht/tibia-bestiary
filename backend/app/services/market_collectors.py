import hashlib
import json
from datetime import datetime,timezone
from fastapi import HTTPException
from sqlmodel import select
from app.models import MarketCollector


def utc(value):return value.replace(tzinfo=timezone.utc)if value.tzinfo is None else value.astimezone(timezone.utc)

def authenticate(request,session):
    auth=request.headers.get('authorization','')
    if not auth.startswith('Bearer mkt_')or len(auth)>100:raise HTTPException(401,'Credencial do coletor inválida.')
    digest=hashlib.sha256(auth[7:].encode()).hexdigest()
    collector=session.exec(select(MarketCollector).where(MarketCollector.token_hash==digest)).first()
    if collector is None or not collector.active or utc(collector.expires_at)<=datetime.now(timezone.utc):
        raise HTTPException(401,'Credencial do coletor expirada ou revogada.')
    request.state.collector_id=collector.id


def allowed_collector(request,session,world):
    collector=session.get(MarketCollector,getattr(request.state,'collector_id',None))if getattr(request.state,'collector_id',None)else None
    if collector is None or not collector.active or utc(collector.expires_at)<=datetime.now(timezone.utc):
        raise HTTPException(401,'Credencial do coletor expirada ou revogada.')
    if world.casefold()not in {w.casefold()for w in collector_worlds(collector)}:
        raise HTTPException(403,'Este coletor não tem acesso ao mundo informado.')
    return collector


def all_worlds(collector):
    return '*'in json.loads(collector.worlds_json)


def collector_worlds(collector):
    if all_worlds(collector):
        from app.services.worlds import get_worlds
        return get_worlds()['names']
    return json.loads(collector.worlds_json)
