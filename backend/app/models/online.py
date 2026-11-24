from datetime import datetime, timezone
from typing import Optional
from sqlmodel import SQLModel, Field


class GuildMember(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    active: bool = True
    invited_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SnapshotImport(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    owner_id: str = Field(index=True)
    character_id: int = Field(foreign_key="character.id", index=True)
    fingerprint: str = Field(unique=True)
    exported_at: datetime
    imported_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
