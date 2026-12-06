from app.schemas.equipment import CharacterEquipment
from app.schemas.character_profile import Gender, CharacterSkills
from pydantic import BaseModel, Field, StrictInt, StrictBool


class CharacterCreate(BaseModel):
    equipment: CharacterEquipment = Field(default_factory=CharacterEquipment)
    gender: Gender | None = None
    skills: CharacterSkills = Field(default_factory=CharacterSkills)
    guild_public: StrictBool = True
    name: str = Field(min_length=1)
    world: str | None = None
    level: int = Field(default=0, ge=0)
    vocation: str | None = None


class CharacterUpdate(BaseModel):
    equipment: CharacterEquipment | None = None
    gender: Gender | None = None
    skills: CharacterSkills | None = None
    name: str | None = Field(default=None, min_length=1)
    world: str | None = None
    level: int | None = Field(default=None, ge=0)
    vocation: str | None = None


class ManualProgressUpdate(BaseModel):
    kills: int = Field(ge=0)
    echo_warden_completed: bool | None = None
    animus_mastery: StrictBool | None = None


class BossProgressUpdate(BaseModel):
    kills: int = Field(ge=0)


class HuntSpotInput(BaseModel):
    spot_slug: str | None = Field(default=None, max_length=160)


class HuntAnalyserInput(BaseModel):
    spot_slug: str | None = Field(default=None, max_length=160)
    text: str = Field(min_length=1)
    adjustments: list["HuntKillUpdate"] = Field(default_factory=list)
    paw_fur_updates: list["HuntPawFurUpdate"] = Field(default_factory=list)
    loot_adjustments: list["HuntLootUpdate"] = Field(default_factory=list)


class HuntKillUpdate(BaseModel):
    creature_id: int | None = None
    name: str | None = None
    kills: int = Field(ge=0)


class HuntPawFurUpdate(BaseModel):
    task_slug: str = Field(min_length=1)
    kills: int = Field(ge=0)


class PawFurProgressUpdate(BaseModel):
    kills: int | None = Field(default=None, ge=0)
    completed_runs: int | None = Field(default=None, ge=0)
    boss_killed: bool | None = None
    active: bool | None = None


class HuntLootUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    amount: StrictInt = Field(ge=0, le=1_000_000_000)


class HuntLootEdits(BaseModel):
    updates: list[HuntLootUpdate] = Field(max_length=2000)


class MarketPriceInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    price: StrictInt | None = Field(ge=0, le=1_000_000_000)
