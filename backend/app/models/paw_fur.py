from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class PawFurProgress(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint("character_id", "task_slug", name="uq_paw_fur_progress_character_task"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    character_id: int = Field(foreign_key="character.id", index=True)
    task_slug: str = Field(index=True)
    kills: int = 0
    completed_runs: int = 0
    boss_killed: bool = False
    active: bool = False
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
