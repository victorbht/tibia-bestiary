from datetime import datetime,timezone
from sqlalchemy import Column,BigInteger,UniqueConstraint
from sqlmodel import SQLModel,Field

class MarketQuoteReport(SQLModel,table=True):
    __table_args__=(UniqueConstraint('owner_id','quote_id','quote_version',name='uq_market_report_owner_version'),)
    id:int|None=Field(default=None,primary_key=True)
    owner_id:str=Field(index=True)
    quote_id:int=Field(sa_column=Column(BigInteger,nullable=False,index=True))
    quote_version:str=Field(max_length=64,index=True)
    snapshot_json:str
    reason:str=Field(max_length=30)
    details:str=Field(default='',max_length=300)
    status:str=Field(default='pending',index=True)
    revision:int=0
    created_at:datetime=Field(default_factory=lambda:datetime.now(timezone.utc))
    resolved_at:datetime|None=None
    resolution_note:str|None=None
    resolved_by:str|None=None

class MarketQuoteModeration(SQLModel,table=True):
    id:int|None=Field(default=None,primary_key=True)
    quote_id:int=Field(sa_column=Column(BigInteger,nullable=False,index=True))
    quote_version:str=Field(max_length=64,index=True)
    decision:str=Field(max_length=20)
    note:str=Field(max_length=300)
    actor_id:str|None=None
    created_at:datetime=Field(default_factory=lambda:datetime.now(timezone.utc))
