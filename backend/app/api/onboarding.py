from datetime import datetime,timezone
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Request,Response
from pydantic import BaseModel,ConfigDict,Field,StrictInt
from sqlmodel import Session
from app.database import get_session,begin_character_write
from app.models import AccountOnboarding
from app.api.online import require_online
from app.services.onboarding import state
router=APIRouter(prefix='/online/onboarding',tags=['getting started'])

class Action(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action:Literal['start','dismiss','complete']
    revision:StrictInt=Field(ge=0)

def owner(request):
    require_online()
    if not request.state.owner_id:raise HTTPException(401,'Entre na sua conta.')
    return request.state.owner_id

@router.get('')
def get_state(request:Request,response:Response,session:Session=Depends(get_session)):
    response.headers['Cache-Control']='private, no-store'
    return state(session,owner(request))

@router.patch('')
def update(payload:Action,request:Request,response:Response,session:Session=Depends(get_session)):
    owner_id=owner(request);begin_character_write(session)
    current=state(session,owner_id);record=session.get(AccountOnboarding,owner_id)
    # A successful retry of the same preference does not overwrite another choice.
    already=payload.action=='dismiss'and current['mode']=='dismissed'or payload.action=='complete'and current['mode']=='completed'or payload.action=='start'and current['mode']=='active'
    if not already:
        if current['revision']!=payload.revision:raise HTTPException(409,'As orientações mudaram em outra sessão. Atualize antes de continuar.')
        if payload.action=='complete'and not current['finished']:raise HTTPException(409,'Os passos ainda não foram concluídos. Atualize as orientações.')
        record=record or AccountOnboarding(owner_id=owner_id)
        if payload.action=='dismiss':record.dismissed=True
        elif payload.action=='complete':record.completed_at=datetime.now(timezone.utc);record.dismissed=False
        else:
            record.dismissed=False
            if current['finished']:record.completed_at=record.completed_at or datetime.now(timezone.utc)
        record.revision+=1;session.add(record);session.commit()
    response.headers['Cache-Control']='private, no-store'
    return state(session,owner_id)
