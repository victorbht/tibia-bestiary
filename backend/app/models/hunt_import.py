from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import UniqueConstraint,Column,Text,text
from sqlmodel import SQLModel, Field


class HuntImport(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint("character_id", "content_hash", name="uq_hunt_import_character_hash"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    character_id: int = Field(foreign_key="character.id", index=True)
    raw_text: str
    content_hash: str = Field(index=True)
    loot_items_json: str = "[]"
    analyser_data_json: str = ""
    progress_json: str = Field(default="{}",sa_column=Column(Text,nullable=False,server_default=text("'{}'")))
    spot_slug: Optional[str] = None
    duration_seconds: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)
