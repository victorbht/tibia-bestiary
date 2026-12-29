"""Owner-triggered level refresh. External I/O never holds a database connection."""
from datetime import datetime, timedelta, timezone
import json
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen
from uuid import uuid4

from fastapi import HTTPException
from sqlmodel import Session

from app.database import begin_character_write
from app.models import Character, CharacterPlanning

KIND = 'level-sync'
AUTO_INTERVAL = timedelta(minutes=30)
ERROR_INTERVAL = timedelta(minutes=5)
MANUAL_INTERVAL = timedelta(minutes=1)
SOURCE = 'https://api.tibiadata.com/v5/character/'


class LevelLookupError(Exception):
    pass


def normalized(name):
    return ' '.join(name.split()).casefold()


def lookup_level(name):
    request = Request(SOURCE + quote(name, safe=''), headers={
        'User-Agent': 'TibiaTracker/1.0', 'Accept': 'application/json'})
    try:
        with urlopen(request, timeout=6) as response:
            raw = response.read(524289)
        if len(raw) > 524288:
            raise ValueError('Oversized response')
        data = json.loads(raw)['character']['character']
        level = data['level']
        if not isinstance(data.get('name'), str) or normalized(data['name']) != normalized(name):
            raise LevelLookupError('O nome retornado não corresponde ao personagem. Confira o nome cadastrado.')
        if type(level) is not int or not 1 <= level <= 100000:
            raise ValueError('Invalid level')
        return level
    except HTTPError as error:
        if error.code == 404:
            raise LevelLookupError('Personagem não encontrado no Tibia. Confira o nome cadastrado.') from None
        raise LevelLookupError('A consulta ao Tibia está indisponível. O level salvo foi mantido.') from None
    except (OSError, ValueError, KeyError, TypeError):
        raise LevelLookupError('Não foi possível confirmar o level no Tibia. O valor salvo foi mantido.') from None


def utcnow():
    return datetime.now(timezone.utc)


def timestamp(value):
    try:
        result = datetime.fromisoformat(value)
        return result.replace(tzinfo=timezone.utc) if result.tzinfo is None else result
    except (ValueError, TypeError):
        return None


def result(character, data, status, message=None):
    return {'character_id': character.id, 'name': character.name, 'level': character.level,
            'status': status, 'message': message or data.get('message'),
            'checked_at': data.get('checked_at'), 'attempted_at': data.get('attempted_at'),
            'retry_at': data.get('retry_at'), 'source': 'TibiaData'}


def refresh_level(session: Session, character_id: int, owner_id, force=False):
    # A short claim serializes concurrent tabs/workers; commit before the request.
    begin_character_write(session)
    character = session.get(Character, character_id)
    if character is None or character.owner_id != owner_id:
        raise HTTPException(404, 'Personagem não encontrado.')
    row = session.get(CharacterPlanning, (character_id, KIND))
    data = dict(row.data) if (row and normalized(row.data.get('name', '')) == normalized(character.name)
                             and row.data.get('saved_level') == character.level) else {}
    now = utcnow()
    attempted = timestamp(data.get('attempted_at'))
    retry_at = timestamp(data.get('retry_at'))
    if attempted and (now - attempted < MANUAL_INTERVAL or
                      not force and not data.get('pending') and retry_at and now < retry_at):
        value = result(character, data, 'busy' if data.get('pending') else 'cached')
        session.rollback()
        return value
    name, previous_level = character.name, character.level
    token = str(uuid4())
    data.update(name=name, saved_level=previous_level, attempted_at=now.isoformat(), retry_at=(now + AUTO_INTERVAL).isoformat(),
                pending=True, token=token)
    row = row or CharacterPlanning(character_id=character_id, kind=KIND)
    row.data = data
    row.revision += 1
    row.updated_at = now
    session.add(row)
    session.commit()
    try:
        level = lookup_level(name)
        error = None
    except LevelLookupError as exc:
        level, error = None, str(exc)

    begin_character_write(session)
    session.expire_all()
    character = session.get(Character, character_id)
    if character is None or character.owner_id != owner_id:
        raise HTTPException(404, 'Personagem não encontrado.')
    row = session.get(CharacterPlanning, (character_id, KIND))
    if row is None or row.data.get('token') != token:
        value = result(character, row.data if row else {}, 'conflict', 'Uma consulta mais recente já foi iniciada.')
        session.rollback()
        return value
    data = dict(row.data)
    data.pop('token', None)
    data['pending'] = False
    if character.name != name or character.level != previous_level:
        status = 'conflict'
        data['message'] = 'O personagem foi editado durante a consulta. O valor editado foi mantido.'
        data['retry_at'] = (utcnow() + MANUAL_INTERVAL).isoformat()
    elif error:
        status = 'failed'
        data['message'] = error
        data['retry_at'] = (utcnow() + ERROR_INTERVAL).isoformat()
    else:
        status = 'updated' if level != previous_level else 'unchanged'
        # A death can lower the level. Keep loadouts intact, even if requirements
        # now exceed it; the equipment picker already reports those incompatibilities.
        character.level = level
        session.add(character)
        data.update(saved_level=level, checked_at=utcnow().isoformat(), message=None)
    row.data = data
    row.updated_at = utcnow()
    session.add(row)
    session.commit()
    session.refresh(character)
    return result(character, data, status)
