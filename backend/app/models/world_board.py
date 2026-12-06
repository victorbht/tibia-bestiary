from datetime import datetime, timezone
from typing import Optional
from sqlmodel import SQLModel, Field


class WorldBoardReport(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    world: str = Field(index=True)
    owner_id: Optional[str] = Field(default=None, index=True)
    character_id: Optional[int] = Field(default=None, index=True)
    author_name: str
    observed_at: datetime = Field(index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    game_date: str = Field(index=True)
    entries_json: str
    fingerprint: str = Field(unique=True)
    reward_eligible: bool = False
    withdrawn: bool = False
    moderation_reason: str = ''


class WorldBoardConfirmation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    report_id: int = Field(foreign_key='worldboardreport.id', index=True)
    owner_id: Optional[str] = Field(default=None, index=True)
    character_id: Optional[int] = Field(default=None, index=True)
    author_name: str
    observed_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    fingerprint: str = Field(unique=True)
    revoked: bool = False
