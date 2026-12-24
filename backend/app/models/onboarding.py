from datetime import datetime
from sqlmodel import SQLModel,Field

class AccountOnboarding(SQLModel,table=True):
    owner_id:str=Field(primary_key=True)
    dismissed:bool=False
    completed_at:datetime|None=None
    revision:int=0
