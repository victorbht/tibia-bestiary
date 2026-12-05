from typing import Literal
from fastapi import APIRouter,Depends
from pydantic import BaseModel,Field
from sqlmodel import Session
from app.database import get_session
from app.services.quest_access import checklist,save_checklist

router=APIRouter(prefix='/characters/{character_id}/quests',tags=['quests'])
class QuestUpdate(BaseModel):
    model_config={'extra':'forbid'}
    status:Literal['unknown','not_started','in_progress','completed']
    unlocked:list[str]=Field(default_factory=list,max_length=30)

@router.get('')
def get_quests(character_id:int,session:Session=Depends(get_session)):
    return checklist(session,character_id)

@router.put('/{quest_slug}')
def put_quest(character_id:int,quest_slug:str,payload:QuestUpdate,session:Session=Depends(get_session)):
    return save_checklist(session,character_id,quest_slug,payload.status,payload.unlocked)
