from datetime import datetime, timezone
from typing import Optional
from sqlmodel import SQLModel, Field


class BestiaryProgress(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    character_id: int = Field(foreign_key="character.id", index=True)
    creature_id: int = Field(foreign_key="creature.id", index=True)
    kills: int = 0
    echo_warden_completed: bool = False
    animus_mastery: bool = False
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
