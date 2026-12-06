from typing import Literal
from pydantic import BaseModel, Field, StrictInt

Gender = Literal['male', 'female']

class CharacterSkills(BaseModel):
    model_config={'extra':'forbid'}
    sword:StrictInt|None=Field(default=None,ge=0,le=1000)
    axe:StrictInt|None=Field(default=None,ge=0,le=1000)
    club:StrictInt|None=Field(default=None,ge=0,le=1000)
    distance:StrictInt|None=Field(default=None,ge=0,le=1000)
    fist:StrictInt|None=Field(default=None,ge=0,le=1000)
    shielding:StrictInt|None=Field(default=None,ge=0,le=1000)
    magic_level:StrictInt|None=Field(default=None,ge=0,le=1000)
    fishing:StrictInt|None=Field(default=None,ge=0,le=1000)
