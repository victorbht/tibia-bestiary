from datetime import datetime
from sqlalchemy import UniqueConstraint
from sqlmodel import SQLModel,Field


class CollectorDiscard(SQLModel,table=True):
    __table_args__=(UniqueConstraint('run_id','item_name',name='uq_collector_discard_item'),)
    id:int|None=Field(default=None,primary_key=True)
    run_id:int=Field(foreign_key='collectorrun.id',index=True)
    item_name:str
    status:str='requested'
    created_at:datetime
    updated_at:datetime
