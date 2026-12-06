from datetime import datetime,timezone
from sqlmodel import SQLModel,Field
class ItemReference(SQLModel,table=True):
    item_name:str=Field(primary_key=True,max_length=200)
    display_name:str=Field(index=True,max_length=200)
    payload_json:str
    checked_at:datetime=Field(default_factory=lambda:datetime.now(timezone.utc))
