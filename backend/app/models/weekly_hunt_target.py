from sqlmodel import Field, SQLModel


class WeeklyHuntTarget(SQLModel, table=True):
    character_id: int = Field(foreign_key="character.id", primary_key=True)
    creature_id: int = Field(foreign_key="creature.id", primary_key=True)
