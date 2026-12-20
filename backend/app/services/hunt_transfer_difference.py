"""Exact transfer deltas from whole, disjoint recorded sessions, never time ratios."""
import json
from fastapi import HTTPException
from app.services.hunt_overlap import grouped_counts, stored_segments, source_snapshot
from app.services.hunt_analyser import parse_hunt_metadata
from app.services.item_market import canonical_item_name


def conflict(message):
    raise HTTPException(409,message+' Nenhum dado foi alterado.')


def _ranges(intervals):
    result=[]
    for a,b in sorted(intervals):
        if b<=a:conflict('O período da hunt não é válido para calcular a diferença.')
        if result and a<result[-1][1]:conflict('Há períodos duplicados no relatório. Revise o histórico antes de transferir.')
        if result and a==result[-1][1]:result[-1]=(result[-1][0],b)
        else:result.append((a,b))
    return result


def _subtract_counts(current,previous):
    total={}
    for rows in previous:
        for key,(name,amount)in rows.items():total[key]=(name,total.get(key,('',0))[1]+amount)
    if any(current.get(key,('',0))[1]<amount for key,(_,amount)in total.items()):
        conflict('As contagens já registradas no destino excedem este relatório. Não é possível calcular uma diferença segura.')
    return [(name,amount-total.get(key,('',0))[1])for key,(name,amount)in current.items()if amount>total.get(key,('',0))[1]]


def _loot(hunt):
    from app.services.hunt_service import _stored_loot_items
    result={}
    for row in _stored_loot_items(hunt):
        key=canonical_item_name(row['name'])
        result[key]=(row['name'],result.get(key,('',0))[1]+row['amount'])
    return result


def _metrics(hunt,others):
    current=parse_hunt_metadata(hunt.raw_text)
    previous=[parse_hunt_metadata(other.raw_text)for other in others]
    values={}
    for key in ('raw_xp_gain','xp_gain','loot','supplies','balance'):
        value=current.get(key)
        if value is None or any(row.get(key)is None for row in previous):values[key]=None;continue
        difference=value-sum(row[key]for row in previous)
        if key!='balance'and difference<0:conflict('Os valores de XP, loot ou supplies do destino excedem o relatório a transferir.')
        values[key]=difference
    if values['balance']is None and values['loot']is not None and values['supplies']is not None:values['balance']=values['loot']-values['supplies']
    return values


def _text(intervals,kills,loot,metrics):
    from app.services.hunt_service import _build_text_hunt_payload
    duration=sum(int((b-a).total_seconds())for a,b in intervals)
    text=_build_text_hunt_payload(start=intervals[0][0],end=intervals[-1][1],duration_seconds=duration,kills=kills,loot=loot)
    labels={'raw_xp_gain':'Raw XP Gain','xp_gain':'XP Gain','loot':'Loot','supplies':'Supplies','balance':'Balance'}
    metadata='\n'.join(f'{labels[key]}: {value}'for key,value in metrics.items()if value is not None)
    return text.replace('Killed Monsters:',metadata+'\nKilled Monsters:',1),duration


def _covering_cumulative(hunt,source,intervals,others):
    """A later cumulative snapshot with the identical start includes this prefix.

    Containment alone is insufficient: all original and credited creature/item
    counters and known monotonic metrics must also be present and nondecreasing.
    Profit is signed and may decrease as later supplies are consumed.
    """
    if len(intervals)!=1:return None
    start,end=intervals[0]
    candidates=[]
    for other in others:
        text,ranges=stored_segments(other)
        if len(ranges)==1 and ranges[0][0]==start and ranges[0][1]>end:
            candidates.append((ranges[0][1],other,text))
    failure=None
    for _,other,text in sorted(candidates,key=lambda row:row[0]):
        try:
            _subtract_counts(grouped_counts(other.raw_text),[grouped_counts(hunt.raw_text)])
            _subtract_counts(_loot(other),[_loot(hunt)])
            _subtract_counts(grouped_counts(text),[grouped_counts(source)])
            _subtract_counts(grouped_counts(text,True),[grouped_counts(source,True)])
            current=parse_hunt_metadata(hunt.raw_text);later=parse_hunt_metadata(other.raw_text)
            for key in ('raw_xp_gain','xp_gain','loot','supplies'):
                if current.get(key)is not None and(later.get(key)is None or current[key]<0 or later[key]<current[key]):
                    conflict('A hunt maior do destino não comprova todos os valores de XP, loot e supplies desta sessão. Revise os relatórios.')
            if current.get('balance')is not None and later.get('balance')is None:
                conflict('A hunt maior do destino não informa o profit acumulado desta sessão. Revise os relatórios.')
            return other
        except HTTPException as error:failure=error
    if failure is not None:
        conflict('A hunt maior do destino tem contagens ou valores incompatíveis com este relatório. A cobertura integral não pôde ser confirmada.')
    return None


def destination_payload(hunt,others,mode):
    """Compute before writing; preserve corrected kills/loot and raw OCR counters separately."""
    if mode not in ('difference','distinct'):raise HTTPException(422,'Modo de sobreposição inválido.')
    source,intervals=stored_segments(hunt)
    overlapping=[];exact=[]
    for other in others:
        other_source,ranges=stored_segments(other)
        if other.content_hash==hunt.content_hash:exact.append(other)
        if any(a<d and c<b for a,b in intervals for c,d in ranges):overlapping.append(other)
        if mode=='distinct'and(other.content_hash==hunt.content_hash or(other in overlapping and source.strip()==other_source.strip())):
            conflict('Este relatório já está no destino. Use Descontar o já registrado para corrigir apenas a origem.')
    base={'raw_text':hunt.raw_text,'loot_items_json':hunt.loot_items_json,'analyser_data_json':hunt.analyser_data_json,
          'duration_seconds':hunt.duration_seconds,'fully_covered':False,'difference':None,'overlaps':overlapping}
    if mode=='distinct'or(not overlapping and not exact):return base
    covering=_covering_cumulative(hunt,source,intervals,overlapping)
    if covering is not None:
        total=sum(count for _,count in grouped_counts(hunt.raw_text).values())
        return {**base,'fully_covered':True,'overlaps':[covering],'difference':{
            'fully_covered':True,'discounted_hunt_ids':[covering.id],'discounted_kills':total,'transferred_kills':0,
            'duration_seconds':0,'raw_xp_gain':0,'xp_gain':0,'loot':0,'supplies':0,'balance':0}}
    found=overlapping or exact
    if not overlapping:
        # Untimed reports can only be reconciled when the complete report matches.
        if len(exact)!=1:conflict('Não há horários suficientes para separar estes relatórios.')
        remaining=[]
    else:
        current=_ranges(intervals)
        used=[]
        for other in found:
            _,ranges=stored_segments(other)
            if any(not any(start<=a and b<=end for start,end in current)for a,b in ranges):
                conflict('O período cruza parcialmente uma hunt do destino. É necessário um relatório apenas do trecho ainda não registrado; não é seguro distribuir kills por tempo.')
            used.extend(ranges)
        used=_ranges(used)
        remaining=[]
        for start,end in current:
            cursor=start
            for a,b in used:
                if b<=start or a>=end:continue
                if cursor<a:remaining.append((cursor,a))
                cursor=b
            if cursor<end:remaining.append((cursor,end))
    # Current/edited counts control progress; unedited snapshots control future
    # accumulated imports. Do not discard Bestiary bonus adjustments in either.
    kills=_subtract_counts(grouped_counts(hunt.raw_text),[grouped_counts(other.raw_text)for other in found])
    loot=_subtract_counts(_loot(hunt),[_loot(other)for other in found])
    raw_kills=_subtract_counts(grouped_counts(source),[grouped_counts(stored_segments(other)[0])for other in found])
    raw_loot=_subtract_counts(grouped_counts(source,True),[grouped_counts(stored_segments(other)[0],True)for other in found])
    metrics=_metrics(hunt,found)
    covered=not remaining
    if covered and any(value is not None and metrics[key]is None for key,value in parse_hunt_metadata(hunt.raw_text).items()if key in metrics):
        conflict('Faltam valores de XP ou loot nos registros do destino para confirmar a cobertura integral sem perder informações.')
    if covered and(kills or loot or raw_kills or raw_loot or any(value not in (None,0)for value in metrics.values())):
        conflict('Todo o período já está no destino, mas as contagens ou valores são diferentes. Revise os ajustes das hunts antes de transferir.')
    duration=sum(int((b-a).total_seconds())for a,b in remaining)
    difference={'fully_covered':covered,'discounted_hunt_ids':[other.id for other in found],
                'discounted_kills':sum(count for _,count in grouped_counts(hunt.raw_text).values())-sum(count for _,count in kills),
                'transferred_kills':sum(count for _,count in kills),'duration_seconds':duration,**metrics}
    if covered:return {**base,'fully_covered':True,'difference':difference,'overlaps':found}
    text,duration=_text(remaining,kills,loot,metrics)
    raw_text,_=_text(remaining,raw_kills,raw_loot,metrics)
    return {**base,'raw_text':text,'loot_items_json':json.dumps({'items':[{'name':name,'amount':amount}for name,amount in loot],'edited':True},ensure_ascii=False),
            'analyser_data_json':source_snapshot(raw_text,remaining),'duration_seconds':duration,'difference':difference,'overlaps':found}
