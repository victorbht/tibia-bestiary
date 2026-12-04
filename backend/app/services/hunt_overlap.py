"""Subtract imported analyser segments, never estimate kills from elapsed time."""
import json
from datetime import datetime

from fastapi import HTTPException
from sqlmodel import Session, select
from app.models import HuntImport
from app.services.hunt_analyser import parse_hunt_session_range, parse_hunt_analyser, parse_looted_items


def stored_segments(hunt):
    if hunt.analyser_data_json:
        data = json.loads(hunt.analyser_data_json)
        return data['text'], [(datetime.fromisoformat(a), datetime.fromisoformat(b)) for a,b in data['intervals']]
    interval = parse_hunt_session_range(hunt.raw_text)
    return hunt.raw_text, [interval] if interval else []


def source_snapshot(text, intervals=None):
    interval = parse_hunt_session_range(text)
    if intervals is None:
        intervals = [interval] if interval else []
    return json.dumps({'text': text, 'intervals': [[a.isoformat(),b.isoformat()] for a,b in intervals]})


def overlap_segments(session: Session, character_id: int, text: str):
    """Return disjoint contained imports and the exact unimported time intervals."""
    current = parse_hunt_session_range(text)
    if current is None:
        return None
    start,end = current
    if end <= start:
        return None
    found=[]
    for hunt in session.exec(select(HuntImport).where(HuntImport.character_id == character_id)).all():
        source,intervals=stored_segments(hunt)
        touching=[(a,b) for a,b in intervals if a < end and start < b]
        if not touching:
            continue
        if any(a < start or b > end for a,b in intervals):
            raise HTTPException(409, 'Este período cruza parcialmente uma hunt já importada. Não é possível separar as kills e o loot por horário. Use um relatório apenas do trecho ainda não registrado ou revise a hunt no histórico.')
        found.append((hunt,source,intervals))
    if not found:
        return None
    intervals=sorted(interval for _,_,ranges in found for interval in ranges)
    cursor=start
    remaining=[]
    previous_end=None
    for a,b in intervals:
        if previous_end is not None and a < previous_end:
            raise HTTPException(409, 'Há hunts sobrepostas no histórico deste período. Revise essas importações antes de adicionar a sessão acumulada para evitar nova duplicação.')
        if cursor < a:
            remaining.append((cursor,a))
        cursor=max(cursor,b)
        previous_end=b
    if cursor < end:
        remaining.append((cursor,end))
    return found,remaining


def grouped_counts(text, loot=False):
    # Local import avoids a module cycle; names use the same normalization as import.
    from app.services.hunt_service import normalize_name
    rows=parse_looted_items(text) if loot else parse_hunt_analyser(text)
    counts={}
    for row in rows:
        key=normalize_name(row.name)
        name,amount=counts.get(key,(row.name,0))
        counts[key]=(name,amount+(row.amount if loot else row.kills))
    return counts


def aggregate_counts(found, loot=False):
    result={}
    for _,text,_ in found:
        for key,(name,amount) in grouped_counts(text,loot).items():
            result[key]=(name,result.get(key,('',0))[1]+amount)
    return result
