from datetime import datetime,timezone
from typing import Optional
from sqlmodel import SQLModel,Field
from sqlalchemy import Column,BigInteger
class MarketObservation(SQLModel,table=True):
    id:Optional[int]=Field(default=None,primary_key=True)
    character_id:int=Field(foreign_key='character.id',index=True)
    item_name:str=Field(index=True,max_length=200)
    display_name:str
    world:Optional[str]=Field(default=None,index=True,max_length=100)
    buy_offer:Optional[int]=Field(default=None,sa_column=Column(BigInteger,nullable=True))
    sell_offer:Optional[int]=Field(default=None,sa_column=Column(BigInteger,nullable=True))
    reference_price:Optional[int]=Field(default=None,sa_column=Column(BigInteger,nullable=True))
    cleared:bool=False
    source:str='manual'
    observed_at:datetime=Field(default_factory=lambda:datetime.now(timezone.utc),index=True)
    created_at:datetime=Field(default_factory=lambda:datetime.now(timezone.utc))
