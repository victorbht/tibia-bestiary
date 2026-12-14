from datetime import datetime
from sqlalchemy import Column,BigInteger
from sqlmodel import SQLModel,Field


class SystemMarketAvailability(SQLModel,table=True):
    id:int|None=Field(default=None,primary_key=True)
    collector_id:int=Field(foreign_key='marketcollector.id',index=True)
    fingerprint:str=Field(unique=True,index=True)
    source_sha256:str
    payload_hash:str
    item_name:str=Field(index=True)
    display_name:str
    world:str=Field(index=True)
    buy_offer:int|None=Field(default=None,sa_column=Column(BigInteger,nullable=True))
    sell_offer:int|None=Field(default=None,sa_column=Column(BigInteger,nullable=True))
    empty_buy:bool
    empty_sell:bool
    observed_at:datetime=Field(index=True)
    created_at:datetime
    cleared:bool=False
