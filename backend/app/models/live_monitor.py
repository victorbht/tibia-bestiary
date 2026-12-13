from sqlmodel import SQLModel,Field


class LiveMonitorPreference(SQLModel,table=True):
    owner_id:str=Field(primary_key=True)
    layout:str='compact'
