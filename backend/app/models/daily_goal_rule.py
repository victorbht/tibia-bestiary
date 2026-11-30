from datetime import date
from sqlmodel import Field, SQLModel


class DailyGoalRule(SQLModel, table=True):
    character_id: int = Field(foreign_key="character.id", primary_key=True)
    effective_day: date = Field(primary_key=True)
    target: int = Field(ge=0)
