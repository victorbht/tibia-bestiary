from datetime import datetime, timezone
from sqlmodel import Field,SQLModel


class QuestProgress(SQLModel,table=True):
    character_id:int=Field(foreign_key='character.id',primary_key=True)
    quest_slug:str=Field(primary_key=True)
    status:str='in_progress'
    unlocked_json:str='[]'
    updated_at:datetime=Field(default_factory=lambda:datetime.now(timezone.utc))
