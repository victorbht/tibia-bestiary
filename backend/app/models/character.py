from typing import Optional
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, JSON, text


class Character(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    owner_id: Optional[str] = Field(default=None, index=True)
    guild_public: bool = False
    badges_public: bool = False
    frame_id: Optional[str] = None
    is_main: bool = False
    name: str = Field(index=True)
    world: Optional[str] = Field(default=None, index=True)
    level: int = Field(default=0, index=True)
    vocation: Optional[str] = Field(default=None, index=True)

    equipment: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False, server_default=text("'{}'")))
    gender: Optional[str] = None
    skills: dict[str,int|None] = Field(default_factory=dict, sa_column=Column(JSON, nullable=False, server_default=text("'{}'")))
