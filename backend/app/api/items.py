from typing import Literal
from fastapi import APIRouter,Depends,Query,HTTPException
from sqlmodel import Session
from app.database import get_session
from app.services.item_catalog import search_catalog,details
router=APIRouter(prefix='/items',tags=['items'])
@router.get('')
def items(q:str=Query(default='',max_length=120),kind:Literal['all','equipment','imbuement','quest']='all',offset:int=Query(default=0,ge=0),limit:int=Query(default=24,ge=1,le=100),session:Session=Depends(get_session)):
    return search_catalog(session,q,kind,offset,limit)
@router.get('/details')
def item_detail(name:str=Query(min_length=1,max_length=120),session:Session=Depends(get_session)):
    if not name.strip():raise HTTPException(422,'Informe o nome do item.')
    return details(session,name)
