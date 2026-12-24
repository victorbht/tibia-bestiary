from app.schemas.character_profile import Gender, CharacterSkills
import hashlib
import json
import os
from datetime import date, datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, StrictBool, StrictInt, model_validator
from sqlmodel import Session, select

from app.database import begin_character_write, get_session
from app.models import Character, Creature, Boss, BestiaryProgress, BosstiaryProgress, GuildMember, SnapshotImport
from app.services.online_auth import online_enabled, provider_request
from app.api.characters import _validate_name
from app.services.bestiary_service import build_bestiary_rows, echo_warden_points
from app.services.bosstiary_service import build_bosstiary_rows, boss_points_earned
from app.services.progress_history import record_change
from app.services.achievements import public_badges
from app.services.frames import frame_catalog, visible_frame, appearance

router = APIRouter(prefix="/online", tags=["online"])


class DeleteAccountInput(BaseModel):
    model_config = {"extra": "forbid"}
    confirmation: Literal["EXCLUIR MINHA CONTA"]
    irreversible: StrictBool

    @model_validator(mode="after")
    def confirm_irreversible(self):
        if self.irreversible is not True:
            raise ValueError("Confirme a exclusão irreversível.")
        return self


@router.delete("/account")
def delete_own_account(payload: DeleteAccountInput, request: Request, response: Response,
                       session: Session = Depends(get_session)):
    require_online()
    owner_id = request.state.owner_id
    if not owner_id:
        raise HTTPException(401, "Entre na sua conta.")
    from app.services.account_deletion import request_deletion, complete_deletion
    request_deletion(session, owner_id, request.state.email)
    completed = complete_deletion(session.bind, owner_id)
    response.status_code = 200 if completed else 202
    return {"status": "deleted" if completed else "pending",
            "message": "Conta e dados excluídos definitivamente." if completed else
            "A exclusão definitiva foi solicitada e o acesso foi bloqueado. A conclusão será tentada automaticamente."}


class VisibilityInput(BaseModel):
    model_config = {'extra': 'forbid'}
    public: StrictBool | None = None
    equipment_public: StrictBool | None = None
    skills_public: StrictBool | None = None
    activity_public: StrictBool | None = None
    cosmetics_public: StrictBool | None = None

    @model_validator(mode='after')
    def has_preferences(self):
        if not self.model_fields_set or any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError('Informe uma preferência de privacidade válida.')
        return self


@router.patch("/characters/{character_id}/visibility")
def visibility(character_id: int, payload: VisibilityInput, request: Request, session: Session = Depends(get_session)):
    require_online()
    begin_character_write(session)
    character = session.get(Character, character_id)
    if character is None or character.owner_id != request.state.owner_id:
        raise HTTPException(404, "Personagem não encontrado.")
    if 'public' in payload.model_fields_set:
        character.guild_public = payload.public
        if not payload.public:
            character.badges_public = False
    for field in ('equipment_public', 'skills_public', 'activity_public', 'cosmetics_public'):
        if field in payload.model_fields_set:
            setattr(character, field, getattr(payload, field))
    session.add(character)
    session.commit()
    return {"id": character.id, "public": character.guild_public, "equipment_public": character.equipment_public, "skills_public": character.skills_public, "activity_public": character.activity_public, "cosmetics_public": character.cosmetics_public}


class BadgeVisibilityInput(BaseModel):
    public: StrictBool


@router.patch("/characters/{character_id}/badges-visibility")
def badge_visibility(character_id: int, payload: BadgeVisibilityInput, request: Request, session: Session = Depends(get_session)):
    require_online()
    begin_character_write(session)
    character = session.get(Character, character_id)
    if character is None or character.owner_id != request.state.owner_id:
        raise HTTPException(404, "Personagem não encontrado.")
    if payload.public:
        raise HTTPException(409, "As badges agora são da conta. Ative o compartilhamento em Configurações → Molduras e badges da conta.")
    record = appearance(session, request.state.owner_id)
    record.badges_public = payload.public
    session.add(record)
    character.badges_public = payload.public
    session.add(character); session.commit()
    return {"id": character.id, "badges_public": character.badges_public}


class FrameInput(BaseModel):
    model_config = {"extra": "forbid"}
    frame_id: str | None = None


def owned_frame_character(character_id, request, session):
    character = session.get(Character, character_id)
    if character is None or character.owner_id != request.state.owner_id:
        raise HTTPException(404, "Personagem não encontrado.")
    return character


@router.get("/characters/{character_id}/frames")
def frames(character_id: int, request: Request, session: Session = Depends(get_session)):
    require_online()
    owned_frame_character(character_id, request, session)
    return frame_catalog(session, request.state.owner_id)


@router.patch("/characters/{character_id}/frames")
def equip_frame(character_id: int, payload: FrameInput, request: Request, session: Session = Depends(get_session)):
    require_online()
    begin_character_write(session)
    character = owned_frame_character(character_id, request, session)
    catalog = frame_catalog(session, request.state.owner_id)
    if payload.frame_id is not None and not any(item["id"] == payload.frame_id and item["unlocked"] for item in catalog["items"]):
        raise HTTPException(422, "Moldura inexistente ou ainda não desbloqueada.")
    record = appearance(session, request.state.owner_id)
    record.frame_id = payload.frame_id
    session.add(record)
    session.commit()
    return {**catalog, "selected": payload.frame_id}


class AppearanceInput(BaseModel):
    model_config = {"extra": "forbid"}
    frame_id: str | None = None
    badges_public: StrictBool | None = None


@router.get("/appearance")
def own_appearance(request: Request, session: Session = Depends(get_session)):
    require_online()
    return frame_catalog(session, request.state.owner_id)


@router.patch("/appearance")
def save_appearance(payload: AppearanceInput, request: Request, session: Session = Depends(get_session)):
    require_online()
    begin_character_write(session)
    catalog = frame_catalog(session, request.state.owner_id)
    record = appearance(session, request.state.owner_id)
    if 'frame_id' in payload.model_fields_set:
        if payload.frame_id is not None and not any(item['id'] == payload.frame_id and item['unlocked'] for item in catalog['items']):
            raise HTTPException(422, "Moldura inexistente ou ainda não desbloqueada.")
        record.frame_id = payload.frame_id
    if 'badges_public' in payload.model_fields_set:
        if payload.badges_public is None:
            raise HTTPException(422, "Informe se deseja compartilhar as badges.")
        record.badges_public = payload.badges_public
    session.add(record)
    session.commit()
    return {**catalog, 'selected': record.frame_id if record.frame_id in {i['id'] for i in catalog['items'] if i['unlocked']} else None,
            'badges_public': record.badges_public}


@router.get("/characters")
def directory(request: Request, session: Session = Depends(get_session)):
    require_online()
    characters = session.exec(select(Character).where(Character.owner_id != None).order_by(Character.name)).all()
    visible = [row for row in characters if row.guild_public or row.owner_id == request.state.owner_id]
    representatives = {}
    for row in visible:
        if row.owner_id not in representatives or row.is_main:
            representatives[row.owner_id] = row.name
    frames_by_owner = {owner: visible_frame(session, next(row for row in visible if row.owner_id == owner)) for owner in representatives}
    sharing_by_owner = {owner: appearance(session, owner).badges_public for owner in representatives}
    return [{"id": row.id, "name": row.name, "world": row.world, "level": row.level,
             "frame_id": frames_by_owner[row.owner_id], "vocation": row.vocation, "public": row.guild_public, "badges_public": sharing_by_owner[row.owner_id],
             "owned": row.owner_id == request.state.owner_id,
             "profile_key": hashlib.sha256(f"community-profile:{row.owner_id}".encode()).hexdigest()[:24],
             "profile_name": representatives[row.owner_id]}
            for row in visible]


def visible_character(public_id, request, session):
    character = session.get(Character, public_id)
    if character is None or not character.owner_id or (
        character.owner_id != request.state.owner_id and not character.guild_public
    ):
        raise HTTPException(404, "Personagem não encontrado.")
    return character


@router.get("/profiles/{public_id}/identity")
def profile_identity(public_id: int, request: Request, session: Session = Depends(get_session)):
    require_online()
    character = visible_character(public_id, request, session)
    return {"frame_id": visible_frame(session, character), "badges": public_badges(session, character)}


@router.get("/profiles/{public_id}")
def profile(public_id: int, request: Request, session: Session = Depends(get_session)):
    require_online()
    character = visible_character(public_id, request, session)
    from app.services.public_character import public_character_details
    from app.services.profile_activity import recent_activity
    owned = character.owner_id == request.state.owner_id
    from app.services.character_cosmetics import gallery, avatar
    return {"cosmetics": gallery(session,character,owned), "cosmetic_avatar": avatar(character) if owned or character.cosmetics_public else None, "character": {"id": character.id, "name": character.name, "world": character.world,
            "level": character.level, "vocation": character.vocation, "gender": character.gender,
            "public": character.guild_public, "owned": owned, "frame_id": visible_frame(session, character)},
            **public_character_details(character, owned),
            "activities": recent_activity(session, character.id) if owned or character.activity_public else None,
            "bestiary": build_bestiary_rows(session, public_id),
            "bosstiary": build_bosstiary_rows(session, public_id), "badges": public_badges(session, character)}


@router.get("/profiles/{public_id}/compare")
def compare_profile(public_id: int, mine: int, request: Request, session: Session = Depends(get_session)):
    require_online()
    theirs = visible_character(public_id, request, session)
    my_character = session.get(Character, mine)
    if my_character is None or my_character.owner_id != request.state.owner_id:
        raise HTTPException(404, "Seu personagem não foi encontrado.")
    if not my_character.guild_public or not theirs.guild_public:
        raise HTTPException(403, "Para comparar, os dois personagens precisam estar públicos. Altere a visibilidade em Configurações.")
    payload = {"mine": my_character.name, "theirs": theirs.name,
        "vocations": {"mine": my_character.vocation, "theirs": theirs.vocation}}
    summaries = {}
    for key, build, identity in (("bestiary", build_bestiary_rows, "creature_id"), ("bosstiary", build_bosstiary_rows, "boss_id")):
        my_rows = {row[identity]: row for row in build(session, mine)}
        their_rows = build(session, public_id)
        point_field = "total_charm_points_earned" if key == "bestiary" else "boss_points_earned"
        summaries[key] = {
            "my_points": sum(row[point_field] for row in my_rows.values()),
            "their_points": sum(row[point_field] for row in their_rows),
            "my_completed": sum(row["completed"] for row in my_rows.values()),
            "their_completed": sum(row["completed"] for row in their_rows),
        }
        rows = []
        for row in their_rows:
            own = my_rows[row[identity]]
            my_kills = min(own["kills"], own["kills_required"])
            their_kills = min(row["kills"], row["kills_required"])
            rows.append({"name": row["name"], "image_url": row.get("image_url"),
                "mine": my_kills, "theirs": their_kills, "required": row["kills_required"],
                "difference": my_kills - their_kills,
                "my_animus": own.get("animus_mastery"), "their_animus": row.get("animus_mastery"),
                "my_echo": own.get("echo_warden_completed"), "their_echo": row.get("echo_warden_completed")})
        payload[key] = rows
    from app.services.equipment_comparison import shared_equipment_comparison
    payload["equipment"] = shared_equipment_comparison(my_character, theirs)
    payload["summaries"] = summaries
    payload["badges"] = {"mine": public_badges(session, my_character), "theirs": public_badges(session, theirs)}
    return payload


def require_online():
    if not online_enabled():
        raise HTTPException(404, "Disponível apenas no serviço online.")


def require_admin(request):
    require_online()
    if not request.state.is_admin:
        raise HTTPException(403, "Acesso de administrador necessário.")


@router.get("/config")
def config(session:Session=Depends(get_session)):
    from app.models.stamina import StaminaPushConfig
    push_config=session.get(StaminaPushConfig,1) if online_enabled() else None
    from app.services.community_market import automatic_sharing
    return {"enabled": online_enabled(), "market_automatic_sharing": automatic_sharing(), "stamina_push_ready": bool(push_config and push_config.scheduler_ready), "url": os.getenv("SUPABASE_URL", "") if online_enabled() else "",
            "anon_key": os.getenv("SUPABASE_ANON_KEY", "") if online_enabled() else ""}


@router.get("/me")
def me(request: Request):
    require_online()
    return {"email": request.state.email, "is_admin": request.state.is_admin}


class Invitation(BaseModel):
    email: str = Field(min_length=3, max_length=254)


@router.post("/invites")
def invite(payload: Invitation, request: Request, session: Session = Depends(get_session)):
    require_admin(request)
    email = payload.email.strip().casefold()
    if "@" not in email or " " in email:
        raise HTTPException(422, "E-mail inválido.")
    result = provider_request("POST", "invite", payload={"email": email}, admin=True)
    member = session.exec(select(GuildMember).where(GuildMember.email == email)).first()
    if member is None:
        member = GuildMember(email=email)
    member.active = True
    session.add(member)
    session.commit()
    return {"email": email, "sent": bool(result)}


@router.get("/members")
def members(request: Request, session: Session = Depends(get_session)):
    require_admin(request)
    return session.exec(select(GuildMember).order_by(GuildMember.email)).all()


class MembershipUpdate(BaseModel):
    active: bool


@router.patch("/members/{member_id}")
def membership(member_id: int, payload: MembershipUpdate, request: Request, session: Session = Depends(get_session)):
    require_admin(request)
    member = session.get(GuildMember, member_id)
    if member is None:
        raise HTTPException(404, "Membro não encontrado.")
    member.active = payload.active
    session.add(member)
    session.commit()
    return {"id": member.id, "active": member.active}


from app.schemas.equipment import CharacterEquipment

class SnapshotCharacter(BaseModel):
    equipment: CharacterEquipment = Field(default_factory=CharacterEquipment)
    gender: Gender | None = None
    skills: CharacterSkills = Field(default_factory=CharacterSkills)
    name: str = Field(min_length=1, max_length=100)
    world: str | None = Field(default=None, max_length=100)
    level: int = Field(default=0, ge=0, le=100000)
    vocation: str | None = Field(default=None, max_length=100)


class SnapshotEntry(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    kills: StrictInt = Field(ge=0, le=2_000_000_000)
    echo_warden_completed: StrictBool = False
    animus_mastery: StrictBool = False


class SnapshotSection(BaseModel):
    items: list[SnapshotEntry] = Field(max_length=5000)


class Snapshot(BaseModel):
    schema_version: Literal[1]
    source: Literal["tibia-bestiary-tracker"]
    exported_at: datetime
    character: SnapshotCharacter
    bestiary: SnapshotSection
    bosstiary: SnapshotSection = Field(default_factory=lambda: SnapshotSection(items=[]))

    @model_validator(mode="after")
    def check_snapshot(self):
        if self.exported_at.tzinfo is None or self.exported_at > datetime.now(timezone.utc):
            raise ValueError("A exportação precisa de uma data válida com fuso horário.")
        for section in (self.bestiary, self.bosstiary):
            names = [" ".join(row.name.split()).casefold() for row in section.items]
            if len(names) != len(set(names)):
                raise ValueError("Criaturas duplicadas na exportação.")
        return self


class SnapshotConfirm(Snapshot):
    guild_public: StrictBool = True


def prepare_snapshot(payload, request, session):
    require_online()
    name = _validate_name(session, payload.character.name)
    creatures = {" ".join(row.name.split()).casefold(): row for row in session.exec(select(Creature))}
    bosses = {" ".join(row.name.split()).casefold(): row for row in session.exec(select(Boss))}
    matched = []
    unknown = []
    total = 0
    for kind, section, catalog in (("bestiary", payload.bestiary, creatures), ("bosstiary", payload.bosstiary, bosses)):
        for row in section.items:
            target = catalog.get(" ".join(row.name.split()).casefold())
            if target is None:
                unknown.append({"catalog": kind, "name": row.name})
                continue
            matched.append((kind, row, target))
            if kind == "bestiary":
                total += min(row.kills, target.kills_required)
    fingerprint = hashlib.sha256(json.dumps(payload.model_dump(mode="json", exclude={"guild_public"}), sort_keys=True).encode()).hexdigest()
    return name, matched, unknown, total, fingerprint


@router.post("/imports/preview")
def preview(payload: Snapshot, request: Request, session: Session = Depends(get_session)):
    name, matched, unknown, total, fingerprint = prepare_snapshot(payload, request, session)
    creatures = [(row, target) for kind, row, target in matched if kind == "bestiary"]
    bosses = [(row, target) for kind, row, target in matched if kind == "bosstiary"]
    completed = sum(row.kills >= target.kills_required for row, target in creatures)
    echoes = sum(row.echo_warden_completed for row, _ in creatures)
    return {"name": name, "entries": len(matched), "unknown": unknown, "valid_kills": total,
            "exported_at": payload.exported_at, "fingerprint": fingerprint,
            "character": {**payload.character.model_dump(), "name": name},
            "summary": {
                "creatures": len(creatures), "creatures_started": sum(row.kills > 0 for row, _ in creatures),
                "completed": completed, "echo_wardens": echoes,
                "animus_masteries": sum(row.animus_mastery for row, _ in creatures),
                "charm_points": sum(target.charm_points for row, target in creatures if row.kills >= target.kills_required) + sum(echo_warden_points(target) for row, target in creatures if row.echo_warden_completed),
                "bosses": len(bosses), "boss_points": sum(boss_points_earned(row.kills, target) for row, target in bosses),
            }}


@router.post("/imports/confirm")
def confirm(payload: SnapshotConfirm, request: Request, session: Session = Depends(get_session)):
    require_online()
    begin_character_write(session)
    name, matched, unknown, total, fingerprint = prepare_snapshot(payload, request, session)
    if unknown:
        raise HTTPException(422, "Há criaturas fora do catálogo. Atualize o catálogo antes de importar.")
    if session.exec(select(SnapshotImport).where(SnapshotImport.fingerprint == fingerprint)).first():
        raise HTTPException(409, "Esta exportação já foi importada.")
    character = Character(**payload.character.model_dump(exclude={"name"}), name=name, owner_id=request.state.owner_id, guild_public=payload.guild_public,
        is_main=session.exec(select(Character).where(Character.owner_id == request.state.owner_id)).first() is None)
    from app.services.onboarding import activate_first_character
    activate_first_character(session,request.state.owner_id)
    session.add(character)
    session.flush()
    for kind, row, target in matched:
        if kind == "bestiary":
            session.add(BestiaryProgress(character_id=character.id, creature_id=target.id,
                kills=row.kills, echo_warden_completed=row.echo_warden_completed, animus_mastery=row.animus_mastery))
        else:
            session.add(BosstiaryProgress(character_id=character.id, boss_id=target.id, kills=row.kills))
    session.add(SnapshotImport(owner_id=request.state.owner_id, character_id=character.id,
        fingerprint=fingerprint, exported_at=payload.exported_at))
    record_change(session, character.id, {}, "baseline", "Importação do progresso offline", reversible=False)
    session.commit()
    session.refresh(character)
    return {"character": character, "valid_kills": total, "baseline": True}


class WeeklyReminderConfirmation(BaseModel):
    cycle_start: date


@router.get("/weekly-reminder")
def get_weekly_reminder(request: Request, session: Session = Depends(get_session)):
    require_online()
    from app.services.weekly_reminder import reminder_status
    return reminder_status(session, request.state.owner_id)


@router.post("/weekly-reminder/acknowledge")
def confirm_weekly_reminder(payload: WeeklyReminderConfirmation, request: Request, session: Session = Depends(get_session)):
    require_online()
    from app.services.weekly_reminder import acknowledge_week
    if not acknowledge_week(session, request.state.owner_id, payload.cycle_start):
        raise HTTPException(409, "A semana mudou. Atualize a página para confirmar as Weekly Tasks da nova semana.")
    return {"acknowledged": True, "cycle_start": payload.cycle_start}
