from datetime import datetime, timezone
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, BigInteger


class MarketCollector(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    token_hash: str = Field(unique=True, index=True)
    worlds_json: str
    active: bool = True
    expires_at: datetime
    created_by: str | None = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=lambda:datetime.now(timezone.utc))


class SystemMarketQuote(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    collector_id: int = Field(foreign_key='marketcollector.id', index=True)
    fingerprint: str = Field(unique=True, index=True)
    source_sha256: str
    payload_hash: str
    item_name: str = Field(index=True)
    display_name: str
    world: str = Field(index=True)
    buy_offer: int = Field(sa_column=Column(BigInteger,nullable=False))
    sell_offer: int = Field(sa_column=Column(BigInteger,nullable=False))
    observed_at: datetime = Field(index=True)
    created_at: datetime = Field(default_factory=lambda:datetime.now(timezone.utc))
    cleared: bool = False
