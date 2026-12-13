"""Confirmed spot associations and conservative suggestions from curated respawns."""
from fastapi import HTTPException
from sqlmodel import Session, select
from sqlalchemy import func
from app.models import HuntImport
from app.services import hunt_planner
from app.services.hunt_analyser import parse_hunt_analyser, parse_hunt_metadata, parse_hunt_duration_seconds


def available_spots():
    return [spot for spot in hunt_planner.HUNT_SPOTS if spot.confidence != 'baixa'
            and spot.source and spot.source.strip().casefold() != 'base curada beta']


def spot_info(slug):
    spot = next((spot for spot in available_spots() if spot.slug == slug), None)
    return {'slug':spot.slug,'name':spot.name,'location':spot.location,'source':spot.source,
            'access_notes':spot.access_notes} if spot else None


def validate_spot(slug):
    if slug is not None and spot_info(slug) is None:
        raise HTTPException(422, 'Este spot não está disponível na base de referências.')


def spot_options(session: Session, character_id: int):
    counts = dict(session.exec(select(HuntImport.spot_slug,func.count()).where(
        HuntImport.character_id == character_id).group_by(HuntImport.spot_slug)).all())
    return [{'slug':spot.slug,'name':spot.name,'location':spot.location,'hunt_count':counts.get(spot.slug,0)}
            for spot in sorted(available_spots(),key=lambda spot:spot.name)]


def suggest_spots(text):
    from app.services.hunt_service import normalize_name
    counts={}
    for row in parse_hunt_analyser(text):
        key=normalize_name(row.name);counts[key]=counts.get(key,0)+row.kills
    suggestions=[]
    for spot in available_spots():
        matches=[{'name':row.name,'kills':counts[normalize_name(row.name)],'density':row.density,
                  'weight':hunt_planner.DENSITY_WEIGHT.get(row.density,1)}
                 for row in spot.creatures if counts.get(normalize_name(row.name),0)>0]
        # A single incidental creature cannot identify a mixed respawn.
        if not matches or (len(matches)<2 and not any(row['weight']>=3 for row in matches)):
            continue
        score=sum(row['kills']*row['weight'] for row in matches)
        suggestions.append({**spot_info(spot.slug),'matches':matches,'score':score,
                            'seasonal':'evento sazonal' in spot.tags})
    suggestions.sort(key=lambda spot:(-spot['score'],-len(spot['matches']),spot['name']))
    return suggestions[:3]


def session_metrics(text, duration):
    values=parse_hunt_metadata(text)
    for key in ('raw_xp_gain','xp_gain','loot','supplies'):
        if values.get(key) is not None and values[key]<0:
            values[key]=None
    if values.get('balance') is None and values.get('loot') is not None and values.get('supplies') is not None:
        values['balance']=values['loot']-values['supplies']
    values['raw_xp_per_hour']=round(values['raw_xp_gain']*3600/duration) if duration>0 and values.get('raw_xp_gain') is not None else None
    values['profit_per_hour']=round(values['balance']*3600/duration) if duration>0 and values.get('balance') is not None else None
    return values


def differential_metrics(text, found):
    current=parse_hunt_metadata(text)
    previous=[parse_hunt_metadata(source) for _,source,_ in found]
    values={}
    for key in ('raw_xp_gain','xp_gain','loot','supplies','balance'):
        value=current.get(key)
        if value is None or any(row.get(key) is None for row in previous):
            values[key]=None
            continue
        diff=value-sum(row[key] for row in previous)
        values[key]=diff if key=='balance' or diff>=0 else None
    if values.get('loot') is not None and values.get('supplies') is not None:
        values['balance']=values['loot']-values['supplies']
    labels={'raw_xp_gain':'Raw XP Gain','xp_gain':'XP Gain','loot':'Loot','supplies':'Supplies','balance':'Balance'}
    return '\n'.join(f'{labels[key]}: {value}' for key,value in values.items() if value is not None)


def compare_spot(session: Session, character_id: int, slug: str, *, since=None, until=None):
    query=select(HuntImport.raw_text,HuntImport.duration_seconds,HuntImport.analyser_data_json).where(
        HuntImport.character_id==character_id,HuntImport.spot_slug==slug)
    if since is not None:query=query.where(HuntImport.created_at>=since)
    if until is not None:query=query.where(HuntImport.created_at<until)
    rows=session.exec(query).all()
    values=[]
    for text,duration,source in rows:
        duration=duration if source else (parse_hunt_duration_seconds(text) or duration)
        values.append((session_metrics(text,duration),duration))
    result={'sessions':len(rows),'duration_seconds':sum(duration for _,duration in values)}
    for key in ('raw_xp_gain','xp_gain','balance'):
        known=[(row[key],duration) for row,duration in values if row.get(key) is not None]
        total=sum(value for value,_ in known)
        duration=sum(seconds for _,seconds in known if seconds>0)
        hourly=[(value,seconds) for value,seconds in known if seconds>0]
        result[key]={'total':total if known else None,'known_sessions':len(known),
                     'per_hour':round(sum(value for value,_ in hourly)*3600/duration) if duration>0 else None}
    return result
