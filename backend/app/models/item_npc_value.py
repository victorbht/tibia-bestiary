from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class ItemNpcValue(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    item_name: str = Field(index=True, unique=True)
    display_name: str
    npc_value: int = 0
    buyers_json: str = "[]"
    primary_type: str | None = None
    notes: str | None = None
    npc_sale_only: bool = False
    source_url: str | None = None
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)
