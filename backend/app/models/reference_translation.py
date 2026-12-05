from datetime import datetime, timezone
from sqlmodel import Field, SQLModel


class ReferenceTranslation(SQLModel, table=True):
    # Public reference text only. Key includes source content, protected names and policy version.
    source_hash: str = Field(primary_key=True)
    translated_text: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
