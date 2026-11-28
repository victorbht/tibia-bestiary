from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import UniqueConstraint
from sqlmodel import SQLModel, Field


class ItemMarketPrice(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("character_id", "item_name", name="uq_market_price_character_item"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    character_id: int = Field(foreign_key="character.id", index=True)
    item_name: str = Field(index=True)
    unit_price: int = Field(ge=0)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
