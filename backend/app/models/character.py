from typing import Optional
from sqlmodel import SQLModel, Field


class Character(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    world: Optional[str] = Field(default=None, index=True)
    level: int = Field(default=0, index=True)
    vocation: Optional[str] = Field(default=None, index=True)
