from datetime import datetime,timezone
from sqlalchemy import UniqueConstraint
from sqlmodel import SQLModel,Field


class CollectorRun(SQLModel,table=True):
    __table_args__=(UniqueConstraint('collector_id','run_key',name='uq_collector_run_key'),)
    id:int|None=Field(default=None,primary_key=True)
    collector_id:int=Field(foreign_key='marketcollector.id',index=True)
    run_key:str
    world:str=Field(index=True)
    group_name:str
    status:str
    sequence:int
    items_json:str
    started_at:datetime
    updated_at:datetime
