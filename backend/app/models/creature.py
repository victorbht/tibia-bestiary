from typing import Optional
from sqlmodel import SQLModel, Field


class Creature(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    bestiary_class: Optional[str] = Field(default=None, index=True)
    difficulty: Optional[str] = Field(default=None, index=True)
    kills_required: int = 0
    stage_1_kills: int = 0
    stage_2_kills: int = 0
    stage_3_kills: int = 0
    charm_points: int = 0
    image_url: Optional[str] = None
    external_id: Optional[str] = Field(default=None, index=True)
