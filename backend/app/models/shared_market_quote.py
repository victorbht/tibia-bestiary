from datetime import datetime,timezone
from typing import Optional
from sqlmodel import SQLModel,Field

class SharedMarketQuote(SQLModel,table=True):
    id:Optional[int]=Field(default=None,primary_key=True)
    observation_id:int=Field(foreign_key='marketobservation.id',unique=True,index=True)
    character_id:int=Field(foreign_key='character.id',index=True)
    owner_id:str=Field(index=True)
    author_name:str
    shared_at:datetime=Field(default_factory=lambda:datetime.now(timezone.utc))
