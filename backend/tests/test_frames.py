from test_online import online, headers


def test_frames_are_owned_and_locked_frames_cannot_be_equipped(online):
    path = '/online/characters/1/frames'
    assert online.get(path).status_code == 401
    assert online.get(path, headers=headers('bob')).status_code == 404
    assert online.patch(path, headers=headers('bob'), json={'frame_id': 'classic'}).status_code == 404
    data = online.get(path, headers=headers()).json()
    assert data['selected'] is None
    assert [item['id'] for item in data['items'] if item['unlocked']] == ['classic']
    for frame in ['bestiary', 'echo', 'boss', 'quest', 'animus', 'fake']:
        assert online.patch(path, headers=headers(), json={'frame_id': frame}).status_code == 422
    assert online.patch(path, headers=headers(), json={'frame_id': 'classic'}).json()['selected'] == 'classic'
    assert online.get(path, headers=headers()).json()['selected'] == 'classic'
    assert online.patch(path, headers=headers(), json={'frame_id': None}).json()['selected'] is None


def test_frame_is_shown_only_on_visible_characters(online):
    online.patch('/online/characters/1/frames', headers=headers(), json={'frame_id': 'classic'})
    online.patch('/online/characters/1/visibility', headers=headers(), json={'public': False})
    assert all(row['id'] != 1 for row in online.get('/online/characters', headers=headers('bob')).json())
    assert online.get('/online/profiles/1', headers=headers('bob')).status_code == 404
    online.patch('/online/characters/1/visibility', headers=headers(), json={'public': True})
    profile = online.get('/online/profiles/1', headers=headers('bob')).json()
    assert profile['character']['frame_id'] == 'classic'
    assert 'metrics' not in profile['character']


def test_corrections_remove_frame_without_using_other_characters(monkeypatch):
    from types import SimpleNamespace
    from app.services import frames
    character = SimpleNamespace(id=7, owner_id='owner', frame_id='echo')
    calls = []
    metrics = {'echo': 5}
    def achievements(session, owner, character_id):
        calls.append((owner, character_id))
        return {'metrics': metrics}
    monkeypatch.setattr(frames, 'build_achievements', achievements)
    assert frames.visible_frame(None, character) == 'echo'
    metrics['echo'] = 4
    assert frames.visible_frame(None, character) is None
    assert calls == [('owner', 7), ('owner', 7)]
