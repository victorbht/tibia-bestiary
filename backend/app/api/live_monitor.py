from typing import Literal
from fastapi import APIRouter,Depends,Request,HTTPException
from pydantic import BaseModel,ConfigDict
from sqlmodel import Session
from app.database import get_session,begin_character_write
from app.models.live_monitor import LiveMonitorPreference

router=APIRouter(prefix='/online/live-monitor',tags=['live monitor'])
LAYOUTS=('compact','bestiary','radial')


class Preference(BaseModel):
    model_config=ConfigDict(extra='forbid')
    layout:Literal['compact','bestiary','radial']


def owner(request):
    key=getattr(request.state,'owner_id',None)
    if not key:raise HTTPException(401,'Entre na sua conta.')
    return key


@router.get('/preferences')
def get_preference(request:Request,session:Session=Depends(get_session)):
    row=session.get(LiveMonitorPreference,owner(request))
    return {'layout':row.layout if row and row.layout in LAYOUTS else'compact'}


@router.patch('/preferences')
def save_preference(body:Preference,request:Request,session:Session=Depends(get_session)):
    key=owner(request);begin_character_write(session)
    row=session.get(LiveMonitorPreference,key)or LiveMonitorPreference(owner_id=key)
    row.layout=body.layout;session.add(row);session.commit()
    return {'layout':row.layout}
