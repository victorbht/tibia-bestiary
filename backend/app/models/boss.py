from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class Boss(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    category: str = Field(default="Archfoe", index=True)
    stage_1_kills: int = 5
    stage_2_kills: int = 20
    stage_3_kills: int = 60
    stage_1_points: int = 10
    stage_2_points: int = 30
    stage_3_points: int = 60
    image_url: Optional[str] = None
    external_id: Optional[str] = Field(default=None, index=True)


class BosstiaryProgress(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    character_id: int = Field(foreign_key="character.id", index=True)
    boss_id: int = Field(foreign_key="boss.id", index=True)
    kills: int = 0
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
