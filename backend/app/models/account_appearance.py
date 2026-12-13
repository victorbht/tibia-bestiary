from sqlmodel import SQLModel, Field


class AccountAppearance(SQLModel, table=True):
    owner_id: str = Field(primary_key=True)
    frame_id: str | None = None
    badges_public: bool = False
