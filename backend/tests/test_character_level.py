from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
from urllib.error import HTTPError

import pytest
from sqlmodel import Session

from app.database import get_session
from app.main import app
from app.models import Character, CharacterPlanning
from app.services import character_level as service
from test_online import online, headers


@contextmanager
def database():
    generator = app.dependency_overrides[get_session]()
    session = next(generator)
    try:
        yield session
    finally:
        generator.close()


@pytest.fixture
def clock(monkeypatch):
    values = [datetime(2026, 12, 29, 12, tzinfo=timezone.utc)]
    monkeypatch.setattr(service, 'utcnow', lambda: values[0])
    return values


def test_only_level_changes_and_both_increases_and_decreases_are_supported(online, monkeypatch, clock):
    with database() as session:
        char = session.get(Character, 1)
        char.level = 500
        char.vocation = 'Elite Knight'
        char.skills = {'sword': 123}
        char.equipment = {'sets': [{'id': 'old', 'slots': {'head': {'name': 'Legacy Item'}}}]}
        session.add(char); session.commit(); session.refresh(char)
        before = char.model_dump()
    values = iter([501, 499])
    monkeypatch.setattr(service, 'lookup_level', lambda name: next(values))
    first = online.post('/characters/1/level-sync', headers=headers()).json()
    assert first['status'] == 'updated' and first['level'] == 501 and first['checked_at']
    clock[0] += timedelta(minutes=31)
    assert online.post('/characters/1/level-sync', headers=headers()).json()['level'] == 499
    after = online.get('/characters/1', headers=headers()).json()
    assert {k: v for k, v in before.items() if k != 'level'} == {k: v for k, v in after.items() if k != 'level'}
    with database() as session:
        data = session.get(CharacterPlanning, (1, service.KIND)).data
        assert 'token' not in data and not data['pending']
        assert 'equipment' not in data and 'other_characters' not in data


def test_automatic_interval_and_manual_refresh_are_enforced_on_the_server(online, monkeypatch, clock):
    calls = []
    monkeypatch.setattr(service, 'lookup_level', lambda name: calls.append(name) or 200)
    assert online.post('/characters/1/level-sync', headers=headers()).json()['status'] == 'updated'
    clock[0] += timedelta(minutes=2)
    assert online.post('/characters/1/level-sync', headers=headers()).json()['status'] == 'cached'
    assert len(calls) == 1
    assert online.post('/characters/1/level-sync?force=true', headers=headers()).json()['status'] == 'unchanged'
    assert len(calls) == 2
    assert online.post('/characters/1/level-sync?force=true', headers=headers()).json()['status'] == 'cached'
    assert len(calls) == 2
    clock[0] += timedelta(minutes=30)
    assert online.post('/characters/1/level-sync', headers=headers()).json()['status'] == 'unchanged'
    assert len(calls) == 3


def test_failures_keep_saved_level_and_do_not_retry_on_every_visit(online, monkeypatch, clock):
    calls = []
    def fail(name):
        calls.append(name)
        raise service.LevelLookupError('Consulta indisponível.')
    monkeypatch.setattr(service, 'lookup_level', fail)
    online.patch('/characters/1', headers=headers(), json={'level': 150})
    value = online.post('/characters/1/level-sync', headers=headers()).json()
    assert value['status'] == 'failed' and value['level'] == 150 and value['checked_at'] is None
    assert online.post('/characters/1/level-sync', headers=headers()).json()['status'] == 'cached'
    assert len(calls) == 1
    clock[0] += timedelta(minutes=5)
    online.post('/characters/1/level-sync', headers=headers())
    assert len(calls) == 2


def test_manual_edits_during_external_lookup_win_and_other_tabs_share_the_claim(online, monkeypatch, clock):
    def lookup(name):
        # A second request can read the claim while the first waits on the provider.
        second = online.post('/characters/1/level-sync?force=true', headers=headers()).json()
        assert second['status'] == 'busy'
        assert online.patch('/characters/1', headers=headers(), json={'level': 777}).status_code == 200
        return 200
    monkeypatch.setattr(service, 'lookup_level', lookup)
    value = online.post('/characters/1/level-sync', headers=headers()).json()
    assert value['status'] == 'conflict' and value['level'] == 777
    assert online.get('/characters/1', headers=headers()).json()['level'] == 777


def test_renaming_invalidates_cached_identity(online, monkeypatch, clock):
    calls = []
    monkeypatch.setattr(service, 'lookup_level', lambda name: calls.append(name) or 100)
    online.post('/characters/1/level-sync', headers=headers())
    online.patch('/characters/1', headers=headers(), json={'name': 'New Name'})
    assert online.post('/characters/1/level-sync', headers=headers()).json()['status'] == 'unchanged'
    assert calls == ['Alice Char', 'New Name']


def test_only_the_owner_can_trigger_a_level_refresh(online, monkeypatch):
    monkeypatch.setattr(service, 'lookup_level', lambda *args: pytest.fail('Unauthorized external request'))
    assert online.post('/characters/1/level-sync').status_code == 401
    assert online.post('/characters/1/level-sync', headers=headers('bob')).status_code == 404
    assert online.post('/characters/999/level-sync', headers=headers()).status_code == 404


def test_editing_level_invalidates_previous_confirmation(online, monkeypatch, clock):
    calls = []
    monkeypatch.setattr(service, 'lookup_level', lambda name: calls.append(name) or 100)
    online.post('/characters/1/level-sync', headers=headers())
    online.patch('/characters/1', headers=headers(), json={'level': 200})
    def fail(name):
        calls.append(name)
        raise service.LevelLookupError('Indisponível.')
    monkeypatch.setattr(service, 'lookup_level', fail)
    value = online.post('/characters/1/level-sync', headers=headers()).json()
    assert value['status'] == 'failed' and value['level'] == 200
    assert value['checked_at'] is None and len(calls) == 2


def test_interrupted_claim_can_be_retried_after_a_minute(online, monkeypatch, clock):
    with database() as session:
        session.add(CharacterPlanning(character_id=1, kind=service.KIND, data={
            'name': 'Alice Char', 'saved_level': 0, 'pending': True, 'token': 'interrupted',
            'attempted_at': clock[0].isoformat(), 'retry_at': (clock[0]+timedelta(minutes=30)).isoformat()}))
        session.commit()
    monkeypatch.setattr(service, 'lookup_level', lambda name: 123)
    assert online.post('/characters/1/level-sync', headers=headers()).json()['status'] == 'busy'
    clock[0] += timedelta(minutes=1)
    assert online.post('/characters/1/level-sync', headers=headers()).json()['level'] == 123


def test_lookup_uses_v5_encoded_name_and_only_extracts_a_valid_level(monkeypatch):
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, size):
            return json.dumps({'character': {'character': {'name': 'Alice Char', 'level': 151},
                'other_characters': [{'name': 'Unrelated Account Character'}]}}).encode()
    def request(value, timeout):
        assert value.full_url == 'https://api.tibiadata.com/v5/character/Alice%20Char'
        assert timeout == 6
        return Response()
    monkeypatch.setattr(service, 'urlopen', request)
    assert service.lookup_level('Alice Char') == 151


@pytest.mark.parametrize('payload', [
    {}, {'character': None}, {'character': {'character': {'name': 'Other Char', 'level': 150}}},
    *[{'character': {'character': {'name': 'Alice Char', 'level': level}}} for level in (None, True, '150', 0, -1, 100001)],
])
def test_malformed_or_wrong_identity_responses_never_become_a_level(monkeypatch, payload):
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self, size): return json.dumps(payload).encode()
    monkeypatch.setattr(service, 'urlopen', lambda *args, **kwargs: Response())
    with pytest.raises(service.LevelLookupError): service.lookup_level('Alice Char')


@pytest.mark.parametrize('error', [TimeoutError(), HTTPError('https://example.invalid', 404, '', {}, None), HTTPError('https://example.invalid', 502, '', {}, None)])
def test_external_errors_are_safe_and_readable(monkeypatch, error):
    def fail(*args, **kwargs): raise error
    monkeypatch.setattr(service, 'urlopen', fail)
    with pytest.raises(service.LevelLookupError): service.lookup_level('Alice Char')
