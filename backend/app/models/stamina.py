from datetime import datetime,timezone
from typing import Optional
from sqlalchemy import UniqueConstraint
from sqlmodel import SQLModel,Field

def now():return datetime.now(timezone.utc)
class CharacterStamina(SQLModel,table=True):
    character_id:int=Field(primary_key=True,foreign_key='character.id')
    revision:int=0
    initial_minutes:int
    logout_at:datetime
    target_minutes:int=2520
    delay_minutes:int=10
    goal_due_at:datetime
    full_due_at:datetime
    online_at:Optional[datetime]=None
    notifications_enabled:bool=False
class PushDevice(SQLModel,table=True):
    id:Optional[int]=Field(default=None,primary_key=True)
    owner_id:str=Field(index=True)
    endpoint_hash:str=Field(unique=True,index=True)
    endpoint:str
    p256dh:str
    auth:str
    created_at:datetime=Field(default_factory=now)
class StaminaDelivery(SQLModel,table=True):
    __table_args__=(UniqueConstraint('character_id','revision','device_id'),)
    id:Optional[int]=Field(default=None,primary_key=True)
    character_id:int=Field(foreign_key='character.id',index=True)
    revision:int
    device_id:int=Field(foreign_key='pushdevice.id',index=True)
    due_at:datetime=Field(index=True)
    next_attempt_at:datetime=Field(index=True)
    status:str=Field(default='pending',index=True)
    attempts:int=0
    delivered_at:Optional[datetime]=None
class StaminaPushConfig(SQLModel,table=True):
    id:int=Field(default=1,primary_key=True)
    public_key:str
    private_key:str
    dispatch_token:str
    public_origin:str=''
    scheduler_ready:bool=False
