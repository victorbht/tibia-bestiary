"""Hunt-linked contributions and valid-kill baselines; legacy journals are read-only evidence."""
import json
from fastapi import HTTPException
from sqlmodel import select
from app.models import ProgressChange,PawFurProgress


def read_ledger(hunt):
    value=json.loads(hunt.progress_json or '{}')
    return value if value.get('version')==1 else None


def baseline(hunt,creature_id,fallback=None):
    data=read_ledger(hunt)
    row=(data or {}).get('bestiary',{}).get(str(creature_id))
    if data is not None:return row.get('previous_kills')if row is not None else None
    return fallback


def make_ledger(session,character_id,imported,paw):
    result={'version':1,'bestiary':{},'bosstiary':{},'paw_fur':{}}
    for row in imported:
        if row.get('catalog')=='bosstiary':result['bosstiary'][str(row['boss_id'])]={'kills':row['added_kills']}
        else:result['bestiary'][str(row['creature_id'])]={'kills':row['added_kills'],'previous_kills':row['previous_kills']}
    for row in paw:
        state=session.exec(select(PawFurProgress).where(PawFurProgress.character_id==character_id,PawFurProgress.task_slug==row['task_slug'])).one()
        result['paw_fur'][row['task_slug']]={'kills':row['added_kills'],'completed_runs':state.completed_runs}
    return result


def unapply_recorded_tasks(session,hunt):
    data=read_ledger(hunt)
    if data is None:return
    pending=[]
    for slug,row in data['paw_fur'].items():
        if not row['kills']:continue
        state=session.exec(select(PawFurProgress).where(PawFurProgress.character_id==hunt.character_id,PawFurProgress.task_slug==slug)).first()
        if state is None or state.completed_runs!=row['completed_runs']or state.kills<row['kills']:
            raise HTTPException(409,'A task desta hunt já foi reiniciada ou corrigida. Confira o histórico antes de retirar suas kills.')
        pending.append((state,row['kills']))
    for state,kills in pending:state.kills-=kills;session.add(state)


def attribution(session,hunt,events=None):
    saved=read_ledger(hunt)
    if saved is not None:return saved
    events=events if events is not None else session.exec(select(ProgressChange).where(ProgressChange.character_id==hunt.character_id).order_by(ProgressChange.id)).all()
    result={'version':1,'bestiary':{},'bosstiary':{},'paw_fur':{}}
    found=False
    for event in events:
        if event.undone_at is not None or event.kind not in ('hunt_import','hunt_edit'):continue
        changes=json.loads(event.changes_json)
        if not any(row['kind']=='hunt'and row['key']==hunt.id for row in changes):continue
        if event.kind=='hunt_import':found=True
        for row in changes:
            kind=row['kind']
            if kind not in result or kind=='version':continue
            before=row['before']or{};after=row['after']or{}
            delta=after.get('kills',0)-before.get('kills',0)
            target=result[kind].setdefault(str(row['key']),{'kills':0})
            target['kills']+=delta
            if kind=='bestiary':target.setdefault('previous_kills',before.get('kills',0))
            if kind=='paw_fur':target['completed_runs']=after.get('completed_runs',0)
    if not found or any(row['kills']<0 for kind in ('bestiary','bosstiary','paw_fur')for row in result[kind].values()):
        raise HTTPException(409,'Esta hunt não tem um registro confiável das contagens aplicadas. A transferência foi bloqueada para preservar o progresso; revise os dados antes de corrigi-la manualmente.')
    return result
