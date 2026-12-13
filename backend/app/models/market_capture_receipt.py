from datetime import datetime, timezone
from sqlmodel import SQLModel, Field


class MarketCaptureReceipt(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    owner_id: str = Field(index=True)
    character_id: int = Field(foreign_key='character.id', index=True)
    fingerprint: str = Field(unique=True, index=True)
    source_sha256: str
    payload_hash: str
    # Keep a tombstone when a quote is deleted: replay must not restore it.
    observation_id: int | None = Field(default=None, foreign_key='marketobservation.id', index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
