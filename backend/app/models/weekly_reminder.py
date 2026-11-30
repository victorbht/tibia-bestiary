from datetime import date
from typing import Optional
from sqlmodel import Field, SQLModel


class WeeklyReminder(SQLModel, table=True):
    owner_id: str = Field(primary_key=True)
    acknowledged_cycle: Optional[date] = None
