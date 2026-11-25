from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class CharacterGoal(SQLModel, table=True):
    character_id: int = Field(foreign_key="character.id", primary_key=True)
    daily_valid_kills: int = 0
    weekly_valid_kills: int = 0
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
