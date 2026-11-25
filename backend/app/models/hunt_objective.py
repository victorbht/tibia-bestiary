from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class HuntObjective(SQLModel, table=True):
    character_id: int = Field(foreign_key="character.id", primary_key=True)
    creature_id: int = Field(foreign_key="creature.id", primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
