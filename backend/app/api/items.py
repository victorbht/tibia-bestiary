from typing import Literal
from fastapi import APIRouter,Depends,Query,HTTPException
from sqlmodel import Session
from app.database import get_session
from app.services.item_catalog import search_catalog,details
router=APIRouter(prefix='/items',tags=['items'])
@router.get('')
def items(q:str=Query(default='',max_length=120),kind:Literal['all','equipment','imbuement','quest','products','consumables','containers','valuables','tools','tokens']='all',offset:int=Query(default=0,ge=0),limit:int=Query(default=24,ge=1,le=100),slot:Literal['head','body','legs','feet','weapon','offhand','neck','ring','extra']|None=None,category:str|None=Query(default=None,max_length=100),vocation:Literal['knight','paladin','sorcerer','druid','monk']|None=None,level_min:int|None=Query(default=None,ge=0,le=3000),level_max:int|None=Query(default=None,ge=0,le=3000),imbue_min:int|None=Query(default=None,ge=0,le=3),classification:int|None=Query(default=None,ge=0,le=5),element:Literal['fire','ice','earth','energy','holy','death']|None=None,protection:Literal['physical','fire','ice','earth','energy','holy','death']|None=None,attribute:str|None=Query(default=None,max_length=100),armor_min:int|None=Query(default=None,ge=0,le=200),defense_min:int|None=Query(default=None,ge=0,le=200),attack_min:int|None=Query(default=None,ge=0,le=200),session:Session=Depends(get_session)):
    if level_min is not None and level_max is not None and level_min>level_max:raise HTTPException(422,'O nível mínimo deve ser menor ou igual ao máximo.')
    return search_catalog(session,q,kind,offset,limit,slot=slot,category=category,vocation=vocation,level_min=level_min,level_max=level_max,imbue_min=imbue_min,classification=classification,element=element,protection=protection,attribute=attribute,armor_min=armor_min,defense_min=defense_min,attack_min=attack_min)
@router.get('/details')
def item_detail(name:str=Query(min_length=1,max_length=120),session:Session=Depends(get_session)):
    if not name.strip():raise HTTPException(422,'Informe o nome do item.')
    from app.services.item_farming import farming_locations
    item=details(session,name)
    return {**item,'farming':farming_locations(session,item.get('dropped_by',[]))}
