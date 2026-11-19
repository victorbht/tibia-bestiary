from datetime import datetime, timezone
from typing import Optional
from sqlmodel import SQLModel, Field


class BestiaryUpdate(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    character_id: int = Field(foreign_key="character.id", index=True)
    creature_id: int = Field(foreign_key="creature.id", index=True)
    previous_kills: int
    new_kills: int
    difference: int
    source: str = Field(index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)
