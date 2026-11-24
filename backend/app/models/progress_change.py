from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


class ProgressChange(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    character_id: int = Field(foreign_key="character.id", index=True)
    kind: str = Field(index=True)
    title: str
    changes_json: str
    reversible: bool = True
    undo_of: Optional[int] = Field(default=None, index=True)
    undone_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)
