"""Community beta: net progress recorded after joining, with immutable rules."""
import json
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, StrictInt
from sqlmodel import Session, select

from app.database import begin_character_write, get_session
from app.models import Character, Creature, CommunityChallenge, ChallengeParticipant, ProgressChange,HuntImport
from app.api.online import require_online

router = APIRouter(prefix="/online/challenges", tags=["challenges"])


def utc(value):
    return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc)


def now():
    return datetime.now(timezone.utc)


class ChallengeInput(BaseModel):
    title: str = Field(min_length=3, max_length=80)
    metric: Literal["valid_kills", "total_kills"]
    duration_hours: Literal[24, 72, 168]
    creature_ids: list[StrictInt] = Field(min_length=1, max_length=100)
    target_kills: StrictInt = Field(default=0, ge=0, le=1_000_000_000)


class JoinInput(BaseModel):
    character_id: StrictInt


def get_challenge(session, challenge_id):
    row = session.get(CommunityChallenge, challenge_id)
    if row is None:
        raise HTTPException(404, "Desafio não encontrado.")
    return row


def payload(row, owner_id, joined=False):
    return {"id": row.id, "title": row.title, "metric": row.metric,
        "target_kills": row.target_kills,
        "creatures": json.loads(row.creatures_json), "created_at": utc(row.created_at).isoformat(),
        "ends_at": utc(row.ends_at).isoformat(), "owned": row.owner_id == owner_id, "joined": joined,
        "status": "cancelled" if row.cancelled else "ended" if now() >= utc(row.ends_at) else "active"}


@router.get("")
def list_challenges(request: Request, session: Session = Depends(get_session)):
    require_online()
    joined = set(session.exec(select(ChallengeParticipant.challenge_id).where(ChallengeParticipant.owner_id == request.state.owner_id)).all())
    rows = session.exec(select(CommunityChallenge).order_by(CommunityChallenge.id.desc()).limit(100)).all()
    return [payload(row, request.state.owner_id, row.id in joined) for row in rows]


@router.post("")
def create_challenge(value: ChallengeInput, request: Request, session: Session = Depends(get_session)):
    require_online()
    begin_character_write(session)
    title = value.title.strip()
    if len(title) < 3:
        raise HTTPException(422, "Informe um título de pelo menos 3 caracteres.")
    active = session.exec(select(CommunityChallenge).where(CommunityChallenge.owner_id == request.state.owner_id,
        CommunityChallenge.cancelled == False, CommunityChallenge.ends_at > now())).all()
    if len(active) >= 10:
        raise HTTPException(409, "Você já tem 10 desafios ativos.")
    ids = set(value.creature_ids)
    creatures = session.exec(select(Creature).where(Creature.id.in_(ids)).order_by(Creature.name)).all()
    if len(creatures) != len(ids) or any(row.kills_required <= 0 for row in creatures):
        raise HTTPException(422, "Selecione criaturas válidas do Bestiary.")
    if value.metric == "valid_kills" and value.target_kills > sum(c.kills_required for c in creatures):
        raise HTTPException(422, "A meta excede o total de kills válidas das criaturas selecionadas.")
    start = now()
    row = CommunityChallenge(owner_id=request.state.owner_id, title=title, metric=value.metric, target_kills=value.target_kills,
        creatures_json=json.dumps([{"id": c.id, "name": c.name, "required": c.kills_required} for c in creatures], ensure_ascii=False),
        created_at=start, ends_at=start + timedelta(hours=value.duration_hours))
    session.add(row); session.commit(); session.refresh(row)
    return payload(row, request.state.owner_id)


@router.post("/{challenge_id}/join")
def join_challenge(challenge_id: int, value: JoinInput, request: Request, session: Session = Depends(get_session)):
    require_online()
    begin_character_write(session)
    row = get_challenge(session, challenge_id)
    if row.cancelled or now() >= utc(row.ends_at):
        raise HTTPException(409, "Este desafio não aceita mais participantes.")
    character = session.get(Character, value.character_id)
    if character is None or character.owner_id != request.state.owner_id:
        raise HTTPException(404, "Seu personagem não foi encontrado.")
    if not character.guild_public:
        raise HTTPException(409, "Escolha um personagem público. Você pode alterar a visibilidade na Comunidade.")
    existing = session.exec(select(ChallengeParticipant).where(ChallengeParticipant.challenge_id == challenge_id,
        ChallengeParticipant.owner_id == request.state.owner_id)).first()
    if existing:
        raise HTTPException(409, "Você já participa deste desafio. O personagem não pode ser trocado.")
    latest = session.exec(select(ProgressChange.id).where(ProgressChange.character_id == character.id).order_by(ProgressChange.id.desc())).first()
    session.add(ChallengeParticipant(challenge_id=challenge_id, owner_id=request.state.owner_id,
        character_id=character.id, after_event_id=latest or 0, joined_at=now()))
    session.commit()
    return {"joined": True}


@router.post("/{challenge_id}/cancel")
def cancel_challenge(challenge_id: int, request: Request, session: Session = Depends(get_session)):
    require_online()
    begin_character_write(session)
    row = get_challenge(session, challenge_id)
    if row.owner_id != request.state.owner_id:
        raise HTTPException(403, "Somente o criador pode cancelar o desafio.")
    if now() >= utc(row.ends_at):
        raise HTTPException(409, "O desafio já terminou.")
    row.cancelled = True; session.add(row); session.commit()
    return {"cancelled": True}


@router.get("/{challenge_id}")
def challenge_detail(challenge_id: int, request: Request, session: Session = Depends(get_session)):
    require_online()
    return build_challenge_detail(challenge_id, request.state.owner_id, session)


def build_challenge_detail(challenge_id: int, owner_id: str, session: Session):
    row = get_challenge(session, challenge_id)
    participants = session.exec(select(ChallengeParticipant).where(ChallengeParticipant.challenge_id == challenge_id)).all()
    creatures = {c["id"]: c for c in json.loads(row.creatures_json)}
    characters = {c.id: c for c in session.exec(select(Character).where(Character.id.in_([p.character_id for p in participants]))).all()} if participants else {}
    visible = [p for p in participants if p.character_id in characters and characters[p.character_id].guild_public]
    ids = [p.character_id for p in visible]
    events = session.exec(select(ProgressChange).where(ProgressChange.character_id.in_(ids),
        ProgressChange.created_at >= row.created_at, ProgressChange.created_at < row.ends_at,
        ProgressChange.undone_at == None, ProgressChange.undo_of == None, ProgressChange.kind != "baseline")).all() if ids else []
    by_character = {}
    # Transfers are corrections, not fresh challenge progress. Original hunt
    # events stop scoring for a character that no longer owns that hunt.
    hunt_owners=dict(session.exec(select(HuntImport.id,HuntImport.character_id)).all())
    for event in events:
        if event.kind in ('hunt_transfer_in','hunt_transfer_out'):continue
        if any(change['kind']=='hunt'and change['key']in hunt_owners and hunt_owners[change['key']]!=event.character_id for change in json.loads(event.changes_json)):continue
        by_character.setdefault(event.character_id, []).append(event)
    leaders = []
    for participant in visible:
        score = manual = 0
        contributions = {key: 0 for key in creatures}
        for event in by_character.get(participant.character_id, []):
            if event.id <= participant.after_event_id or utc(event.created_at) < utc(participant.joined_at):
                continue
            for change in json.loads(event.changes_json):
                if change["kind"] != "bestiary" or change["key"] not in creatures:
                    continue
                before = max(0, (change["before"] or {}).get("kills", 0))
                after = max(0, (change["after"] or {}).get("kills", 0))
                if row.metric == "valid_kills":
                    cap = creatures[change["key"]]["required"]
                    before, after = min(before, cap), min(after, cap)
                delta = after - before
                score += delta
                contributions[change["key"]] += delta
                if event.kind == "manual_bestiary":
                    manual += delta
        character = characters[participant.character_id]
        score = max(0, score)
        leaders.append({"character_id": character.id, "name": character.name, "vocation": character.vocation, "score": score,
            "progress_percent": min(round(score / row.target_kills * 100, 2), 100) if row.target_kills else None,
            "remaining_kills": max(0, row.target_kills - score) if row.target_kills else None,
            "target_reached": bool(row.target_kills and score >= row.target_kills and not row.cancelled),
            "creatures": [{"id": key, "name": creatures[key]["name"], "kills": value} for key, value in contributions.items()],
            "manual_delta": manual, "mine": participant.owner_id == owner_id,
            "joined_at": utc(participant.joined_at).isoformat()})
    leaders.sort(key=lambda item: (-item["score"], item["name"].casefold()))
    for index, leader in enumerate(leaders):
        leader["rank"] = index + 1 if index == 0 or leader["score"] != leaders[index-1]["score"] else leaders[index-1]["rank"]
    own = next((p for p in participants if p.owner_id == owner_id), None)
    return {**payload(row, owner_id, own is not None), "leaderboard": leaders,
        "summary": {"participants": len(leaders), "target_reached": sum(leader["target_reached"] for leader in leaders)},
        "updated_at": now().isoformat(),
        "my_hidden": bool(own and not characters.get(own.character_id, Character(name="")).guild_public)}
