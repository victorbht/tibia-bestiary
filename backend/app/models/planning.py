from datetime import datetime,timezone
from sqlalchemy import Column,JSON
from sqlmodel import SQLModel,Field
class CharacterPlanning(SQLModel,table=True):
    character_id:int=Field(foreign_key='character.id',primary_key=True)
    kind:str=Field(primary_key=True,max_length=20)
    data:dict=Field(default_factory=dict,sa_column=Column(JSON,nullable=False))
    revision:int=0
    updated_at:datetime=Field(default_factory=lambda:datetime.now(timezone.utc))
