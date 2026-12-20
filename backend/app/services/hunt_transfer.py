"""Atomic owned-character transfers. Never subtract guessed or clamped contributions."""
import hashlib
import json
from datetime import datetime,timezone
from fastapi import HTTPException
from sqlmodel import select
from app.database import begin_character_write
from app.models import Character,HuntImport,Creature,Boss,BestiaryProgress,BestiaryUpdate,BosstiaryProgress,PawFurProgress,ProgressChange
from app.services.hunt_ledger import attribution
from app.services.hunt_overlap import stored_segments,grouped_counts
from app.services.hunt_analyser import parse_hunt_metadata
from app.services.progress_history import capture_state,record_change


def stamp(value):return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc)


def _progress(session,model,character_id,field,key):
    return session.exec(select(model).where(model.character_id==character_id,getattr(model,field)==key)).first()


def _blocked():
    raise HTTPException(409,'O progresso de uma criatura, boss ou task desta hunt foi corrigido manualmente depois dela, ou as contagens não permitem uma retirada segura. A transferência foi bloqueada para não descontar kills de outras hunts. Revise o histórico de alterações.')


def _guard_history(session,character_id,hunt,identities,events):
    additive={'hunt_import','hunt_edit','hunt_loot','hunt_spot','hunt_transfer_in','hunt_transfer_out'}
    for event in events:
        if stamp(event.created_at)<stamp(hunt.created_at)or event.kind in additive:continue
        for change in json.loads(event.changes_json):
            identity=(change['kind'],str(change['key']))
            if identity not in identities:continue
            before=change['before']or{};after=change['after']or{}
            fields=('kills','completed_runs','boss_killed')if change['kind']=='paw_fur'else('kills',)
            if any(before.get(field,0)!=after.get(field,0)for field in fields):_blocked()
    creature_ids=[int(key)for kind,key in identities if kind=='bestiary']
    if creature_ids:
        updates=session.exec(select(BestiaryUpdate).where(BestiaryUpdate.character_id==character_id,BestiaryUpdate.creature_id.in_(creature_ids),BestiaryUpdate.created_at>=hunt.created_at)).all()
        if any(row.difference and row.source not in ('hunt_analyser','hunt_analyser_edit','hunt_analyser_rollback','hunt_transfer_in','hunt_transfer_out')for row in updates):_blocked()


def _destination_counts(session,text):
    creatures={' '.join(row.name.lower().split()):row for row in session.exec(select(Creature)).all()}
    bosses={' '.join(row.name.lower().split()):row for row in session.exec(select(Boss)).all()}
    result={'version':1,'bestiary':{},'bosstiary':{},'paw_fur':{}}
    for key,(_,kills)in grouped_counts(text).items():
        creature=creatures.get(key);boss=bosses.get(key)if creature is None else None
        if creature:result['bestiary'][str(creature.id)]={'kills':kills}
        elif boss:result['bosstiary'][str(boss.id)]={'kills':kills}
    return result


def _session_review(hunt,intervals):
    metadata=parse_hunt_metadata(hunt.raw_text)
    creatures=[{'name':name,'kills':kills}for name,kills in grouped_counts(hunt.raw_text).values()]
    return {'id':hunt.id,'intervals':[[a.isoformat(),b.isoformat()]for a,b in intervals],
            'total_kills':sum(row['kills']for row in creatures),'creatures':creatures,
            'xp_gain':metadata.get('xp_gain'),'balance':metadata.get('balance')}


def _rebase(session,character_id,hunt,all_hunts,events,affected,incoming):
    """Rebuild explicit baselines from current totals minus proven later hunt increments.

    Manual resets after the effective date are rejected before reaching here.
    Thus edited hunts can be replayed by their current effective counts without
    moving old audit rows or manufacturing today's kills at the old timestamp.
    """
    if not affected:return {}
    cutoff=(stamp(hunt.created_at),hunt.id)
    future=[h for h in all_hunts if (stamp(h.created_at),h.id)>=cutoff]
    ledgers={h.id:attribution(session,h,events)for h in future}
    initial={}
    for key in affected:
        progress=_progress(session,BestiaryProgress,character_id,'creature_id',int(key))
        initial[key]=(progress.kills if progress else 0)-sum(d['bestiary'].get(key,{}).get('kills',0)for d in ledgers.values())
        if initial[key]<0:_blocked()
    after=[h for h in future if h.id!=hunt.id]
    if incoming is not None:after.append(hunt);ledgers[hunt.id]=incoming
    result={};running=initial.copy()
    for row in sorted(after,key=lambda h:(stamp(h.created_at),h.id)):
        ledger=ledgers[row.id]
        for key in affected:
            contribution=ledger['bestiary'].get(key)
            if contribution is None:continue
            contribution['previous_kills']=running[key]
            running[key]+=contribution['kills']
        result[row.id]=ledger
    return result


def _plan(session,source_id,hunt_id,destination_id,include_paw_fur,owner_id=None,overlap_mode="difference"):
    source=session.get(Character,source_id);destination=session.get(Character,destination_id);hunt=session.get(HuntImport,hunt_id)
    if source is None or destination is None or hunt is None or hunt.character_id!=source_id:
        raise HTTPException(404,'Hunt ou personagem não encontrado.')
    if source.owner_id!=destination.owner_id or(owner_id is not None and(source.owner_id!=owner_id or destination.owner_id!=owner_id)):
        raise HTTPException(404,'Personagem de destino não encontrado.')
    if source_id==destination_id:raise HTTPException(422,'Escolha outro personagem para receber a hunt.')
    hunts={cid:session.exec(select(HuntImport).where(HuntImport.character_id==cid).order_by(HuntImport.created_at,HuntImport.id)).all()for cid in (source_id,destination_id)}
    _,source_intervals=stored_segments(hunt)
    from app.services.hunt_transfer_difference import destination_payload
    payload=destination_payload(hunt,hunts[destination_id],overlap_mode)
    overlaps=[_session_review(other,stored_segments(other)[1])for other in payload['overlaps']]
    events={cid:session.exec(select(ProgressChange).where(ProgressChange.character_id==cid).order_by(ProgressChange.id)).all()for cid in hunts}
    outgoing=attribution(session,hunt,events[source_id]);incoming=({'version':1,'bestiary':{},'bosstiary':{},'paw_fur':{}}if payload['fully_covered']else _destination_counts(session,payload['raw_text']))
    identities={cid:{(kind,key)for kind in ('bestiary','bosstiary','paw_fur')for key,value in ledger[kind].items()if value['kills']>0}for cid,ledger in ((source_id,outgoing),(destination_id,incoming))}
    for cid in hunts:_guard_history(session,cid,hunt,identities[cid],events[cid])
    moves=[]
    for kind,model,field in (('bestiary',BestiaryProgress,'creature_id'),('bosstiary',BosstiaryProgress,'boss_id')):
        for key in sorted(outgoing[kind].keys()|incoming[kind].keys(),key=int):
            target=session.get(Creature if kind=='bestiary'else Boss,int(key))
            if target is None:_blocked()
            removed=outgoing[kind].get(key,{}).get('kills',0);added=incoming[kind].get(key,{}).get('kills',0)
            # Catalog drift must not redirect a contribution to a different mob.
            raw=grouped_counts(hunt.raw_text).get(' '.join(target.name.lower().split()),('',0))[1]
            if removed and removed!=raw:_blocked()
            old=_progress(session,model,source_id,field,int(key));new=_progress(session,model,destination_id,field,int(key))
            previous=old.kills if old else 0;next_previous=new.kills if new else 0
            if previous<removed:_blocked()
            moves.append({'name':target.name,'key':int(key),'catalog':kind,'removed_kills':removed,'added_kills':added,'source_before':previous,'source_after':previous-removed,'destination_before':next_previous,'destination_after':next_previous+added})
    source_paw=[]
    from app.services.paw_fur_service import active_paw_fur_matches,PAW_FUR_TASKS
    task_names={task.slug:task.name for task in PAW_FUR_TASKS}
    for slug,contribution in outgoing['paw_fur'].items():
        if not contribution['kills']:continue
        progress=_progress(session,PawFurProgress,source_id,'task_slug',slug)
        if progress is None or progress.completed_runs!=contribution['completed_runs']or progress.kills<contribution['kills']:_blocked()
        source_paw.append({'name':task_names.get(slug,slug),'task_slug':slug,'kills':contribution['kills']})
    matched=active_paw_fur_matches(session,destination_id,{key:count for key,(_,count)in grouped_counts(payload['raw_text']).items()})if include_paw_fur and not payload['fully_covered']else[]
    destination_paw=[{'name':r['task_name'],'task_slug':r['task_slug'],'kills':r['applied_kills']}for r in matched if r['applied_kills']]
    for row in destination_paw:
        progress=_progress(session,PawFurProgress,destination_id,'task_slug',row['task_slug'])
        incoming['paw_fur'][row['task_slug']]={'kills':row['kills'],'completed_runs':progress.completed_runs}
    ledgers={source_id:_rebase(session,source_id,hunt,hunts[source_id],events[source_id],set(outgoing['bestiary']),None),destination_id:_rebase(session,destination_id,hunt,hunts[destination_id],events[destination_id],set(incoming['bestiary']),incoming)}
    # Boss-only / unmatched-only sessions still retain their own attribution.
    if not payload['fully_covered']:ledgers[destination_id][hunt.id]=incoming
    state={str(cid):capture_state(session,cid,hunt_ids=[h.id for h in hunts[cid]])for cid in hunts}
    token=hashlib.sha256(json.dumps({'state':state,'events':{str(cid):[e.id for e in rows]for cid,rows in events.items()},'target':destination_id,'paw':include_paw_fur,'hunt':hunt_id,'overlap_mode':overlap_mode},sort_keys=True,default=str).encode()).hexdigest()
    valid=sum(min(r['added_kills'],max(0,session.get(Creature,r['key']).kills_required-incoming['bestiary'][str(r['key'])]['previous_kills']))for r in moves if r['catalog']=='bestiary'and r['added_kills']>0)
    public={'token':token,'source':{'id':source_id,'name':source.name},'destination':{'id':destination_id,'name':destination.name},'created_at':hunt.created_at,'creatures':[{k:v for k,v in r.items()if k!='key'}for r in moves],
            'source_paw_fur':source_paw,'destination_paw_fur':destination_paw,'significant_kills':valid,'total_kills':sum(count for _,count in grouped_counts(hunt.raw_text).values()),
            'source_hunt':_session_review(hunt,source_intervals),'overlapping_hunts':overlaps,'overlap_mode':overlap_mode,'difference':payload['difference']}
    return public,hunt,ledgers,moves,source_paw,destination_paw,payload


def preview_transfer(session,source_id,hunt_id,destination_id,include_paw_fur=False,owner_id=None,overlap_mode="difference"):
    return _plan(session,source_id,hunt_id,destination_id,include_paw_fur,owner_id,overlap_mode)[0]


def transfer_hunt(session,source_id,hunt_id,destination_id,token,include_paw_fur=False,owner_id=None,confirm_distinct_sessions=False,overlap_mode="difference"):
    begin_character_write(session)
    preview,hunt,ledgers,moves,source_paw,destination_paw,payload=_plan(session,source_id,hunt_id,destination_id,include_paw_fur,owner_id,overlap_mode)
    if preview['token']!=token:raise HTTPException(409,'Os dados mudaram desde a prévia. Confira uma nova prévia antes de transferir.')
    if overlap_mode=='distinct'and preview['overlapping_hunts']and not confirm_distinct_sessions:
        raise HTTPException(409,'Há hunts com horários coincidentes no destino. Confira os relatórios da prévia e confirme que são sessões diferentes antes de transferir. Nenhum dado foi alterado.')
    before={cid:capture_state(session,cid,hunt_id)for cid in (source_id,destination_id)}
    from app.services.bosstiary_service import set_boss_progress_absolute
    from app.services.bestiary_service import set_progress_absolute
    for move in moves:
        for cid,prefix,source in ((source_id,'source','hunt_transfer_out'),(destination_id,'destination','hunt_transfer_in')):
            if move[prefix+'_before']==move[prefix+'_after']:continue
            if move['catalog']=='bestiary':
                set_progress_absolute(session,cid,session.get(Creature,move['key']),move[prefix+'_after'],source)
            else:set_boss_progress_absolute(session,cid,session.get(Boss,move['key']),move[prefix+'_after'])
    for row in source_paw:
        progress=_progress(session,PawFurProgress,source_id,'task_slug',row['task_slug'])
        progress.kills-=row['kills'];progress.updated_at=datetime.now(timezone.utc);session.add(progress)
    from app.services.paw_fur_service import apply_paw_fur_hunt_updates
    if apply_paw_fur_hunt_updates(session,destination_id,destination_paw)is None:raise HTTPException(409,'As tasks do destino mudaram. Confira uma nova prévia.')
    if not payload['fully_covered']:
        from app.services.hunt_service import content_hash
        hunt.character_id=destination_id
        hunt.raw_text=payload['raw_text'];hunt.content_hash=content_hash(payload['raw_text'])
        hunt.loot_items_json=payload['loot_items_json'];hunt.analyser_data_json=payload['analyser_data_json'];hunt.duration_seconds=payload['duration_seconds']
    for cid,rows in ledgers.items():
        for row_id,ledger in rows.items():
            record=hunt if row_id==hunt.id else session.get(HuntImport,row_id)
            record.progress_json=json.dumps(ledger,ensure_ascii=False);session.add(record)
    if payload['fully_covered']:session.delete(hunt)
    else:session.add(hunt)
    note=(' · Apenas correção da origem; sessão já registrada no destino'if payload['fully_covered']else' · Diferença após desconto das hunts do destino')if payload['difference']else(' · Sessões distintas confirmadas'if preview['overlapping_hunts']else'')
    record_change(session,source_id,before[source_id],'hunt_transfer_out',f"Hunt #{hunt.id} transferida para {preview['destination']['name']}"+note,hunt_id=hunt.id,reversible=False)
    title=f"Hunt #{hunt.id} recebida de {preview['source']['name']}"+note
    receipt=record_change(session,destination_id,before[destination_id],'hunt_transfer_in',title,hunt_id=hunt.id,reversible=False)
    if receipt is None:session.add(ProgressChange(character_id=destination_id,kind='hunt_transfer_in',title=title,changes_json='[]',reversible=False))
    from app.services.streaks import start_streak_tracking
    if preview['significant_kills']:start_streak_tracking(session,destination_id)
    session.commit()
    return {'transferred':True,'hunt_id':hunt.id,'source_character_id':source_id,'destination_character_id':destination_id,'significant_kills':preview['significant_kills'],'fully_covered':payload['fully_covered']}
