"""Compare confirmed personal hunts over equal local calendar intervals."""
from datetime import datetime,time,timedelta,timezone
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
from fastapi import HTTPException
from sqlalchemy import and_,or_
from sqlmodel import select
from app.models import HuntImport
from app.services.hunt_spots import available_spots
from app.services.hunt_performance import personal_performance,_aggregate

METRICS=('raw_xp_gain','profit','valid_kills')


def stamp(value):return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc)


def change(current,previous):
    if current is None or previous is None:return {'delta':None,'percent':None}
    delta=current-previous
    return {'delta':delta,'percent':round(delta/abs(previous)*100,1)if previous else None}


def build_weekly_performance(session,character_id,tz,end=None):
    try:zone=ZoneInfo(tz)
    except (ZoneInfoNotFoundError,ValueError):raise HTTPException(400,'Fuso horário inválido.')
    today=end or datetime.now(timezone.utc).astimezone(zone).date()
    monday=today-timedelta(days=today.weekday())
    dates={'current':(monday,today),'previous':(monday-timedelta(days=7),today-timedelta(days=7))}
    bounds={key:(datetime.combine(a,time.min,zone).astimezone(timezone.utc),datetime.combine(b+timedelta(days=1),time.min,zone).astimezone(timezone.utc))for key,(a,b)in dates.items()}
    hunts=session.exec(select(HuntImport).where(HuntImport.character_id==character_id,or_(*[
        and_(HuntImport.created_at>=a,HuntImport.created_at<b)for a,b in bounds.values()])).order_by(HuntImport.created_at,HuntImport.id)).all()
    spots={spot.slug:spot for spot in available_spots()}
    included=[hunt for hunt in hunts if hunt.spot_slug in spots]
    samples=personal_performance(session,character_id,{h.spot_slug:set()for h in included},hunts=included)
    periods={}
    for period,(a,b)in bounds.items():
        all_hunts=[h for h in hunts if a<=stamp(h.created_at)<b]
        count=sum(h.spot_slug in spots for h in all_hunts)
        periods[period]={'start':dates[period][0],'end':dates[period][1],'start_at':a,'end_at_exclusive':b,'total_sessions':len(all_hunts),'associated_sessions':count,'excluded_sessions':len(all_hunts)-count}
    items=[]
    for slug,group in samples.items():
        item={'slug':slug,'name':spots[slug].name}
        for period,(a,b)in bounds.items():
            rows=[row for row in group['samples']if a<=stamp(datetime.fromisoformat(row['recorded_at']))<b]
            item[period]={'sessions':len(rows),'timed_sessions':sum(r['duration_seconds']>0 for r in rows),
                'duration_seconds':sum(max(0,r['duration_seconds'])for r in rows),
                'complete_sessions':sum(r['duration_seconds']>0 and all(r[key]is not None for key in METRICS)for r in rows),
                **{key:_aggregate(rows,key)for key in METRICS}}
        item['change']={key:change(item['current'][key]['per_hour'],item['previous'][key]['per_hour'])for key in METRICS}
        items.append(item)
    return {'timezone':tz,'date_basis':'imported_at','comparison':'same_weekdays_previous_week','periods':periods,
            'min_reliable_sessions':3,'items':sorted(items,key=lambda row:row['name'].casefold())}
