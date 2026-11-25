from datetime import datetime, timezone
from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class CommunityChallenge(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    owner_id: str = Field(index=True)
    title: str
    metric: str
    target_kills: int = 0
    creatures_json: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), index=True)
    ends_at: datetime
    cancelled: bool = False


class ChallengeParticipant(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("challenge_id", "owner_id", name="uq_challenge_owner"),)
    id: int | None = Field(default=None, primary_key=True)
    challenge_id: int = Field(foreign_key="communitychallenge.id", index=True)
    owner_id: str = Field(index=True)
    character_id: int = Field(foreign_key="character.id", index=True)
    joined_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    after_event_id: int = 0
