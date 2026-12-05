from datetime import datetime, timezone
from sqlmodel import Field, SQLModel


class AccountDeletion(SQLModel, table=True):
    # Durable until both the identity provider and local purge have completed.
    owner_id: str = Field(primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
