"""User-entered equipment; unknown attributes remain unknown, never assumed zero."""
from typing import Literal, Annotated
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, model_validator, field_validator

Element = Literal['physical','earth','fire','death','energy','holy','ice']
Slot = Literal['head','body','legs','feet','weapon','offhand','neck','ring','extra']
class EquipmentItem(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(min_length=1,max_length=120)
    enabled: StrictBool = True
    armor: StrictInt | None = Field(default=None,ge=0,le=1000)
    defense: StrictInt | None = Field(default=None,ge=0,le=1000)
    defense_modifier: StrictInt | None = Field(default=None,ge=-100,le=100)
    hands: Literal[1,2] = 1
    offhand_kind: Literal['shield','spellbook','quiver'] = 'shield'
    protections: dict[Element,Annotated[float,Field(strict=True)]] = Field(default_factory=dict)
    protections_confirmed: StrictBool = False
    @field_validator('hands',mode='before')
    @classmethod
    def valid_hands(cls,value):
        if type(value) is not int: raise ValueError('Número de mãos inválido.')
        return value
    @model_validator(mode='after')
    def valid(self):
        import math
        if not self.name.strip(): raise ValueError('Informe o nome do item.')
        if any(not math.isfinite(v) or v < -100 or v > 100 for v in self.protections.values()):
            raise ValueError('Proteções devem estar entre -100 e 100%.')
        return self
class EquipmentSet(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(min_length=1,max_length=64,pattern=r'^[a-zA-Z0-9_-]+$')
    name: str = Field(min_length=1,max_length=60)
    slots: dict[Slot,EquipmentItem] = Field(default_factory=dict)
    @model_validator(mode='after')
    def valid(self):
        if not self.name.strip(): raise ValueError('Informe o nome do conjunto.')
        weapon=self.slots.get('weapon'); offhand=self.slots.get('offhand')
        if weapon and offhand and weapon.enabled and offhand.enabled and weapon.hands==2 and offhand.offhand_kind!='quiver':
            raise ValueError('Arma de duas mãos não pode ser combinada com escudo ou spellbook ativo.')
        if weapon and offhand and weapon.enabled and offhand.enabled and offhand.offhand_kind=='quiver' and weapon.hands!=2:
            raise ValueError('Confira a arma de duas mãos para usar aljava.')
        return self
class EquipmentPrice(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name:str=Field(min_length=1,max_length=120)
    world:str=Field(min_length=1,max_length=100)
    unit_price:StrictInt=Field(ge=0,le=1_000_000_000_000)
    updated_at:str=Field(min_length=1,max_length=60)

class CharacterEquipment(BaseModel):
    model_config = ConfigDict(extra='forbid')
    prices:list[EquipmentPrice]=Field(default_factory=list,max_length=1000)
    active_id: str | None = None
    sets: list[EquipmentSet] = Field(default_factory=list,max_length=8)
    @model_validator(mode='after')
    def valid(self):
        ids=[s.id for s in self.sets]
        if len(ids)!=len(set(ids)): raise ValueError('Conjuntos duplicados.')
        if self.active_id is not None and self.active_id not in ids: raise ValueError('Conjunto ativo inexistente.')
        return self

class EquipmentPriceEdit(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name:str=Field(min_length=1,max_length=120)
    unit_price:StrictInt|None=Field(default=None,ge=0,le=1_000_000_000_000)
class EquipmentPriceInput(BaseModel):
    prices:list[EquipmentPriceEdit]=Field(max_length=120)
