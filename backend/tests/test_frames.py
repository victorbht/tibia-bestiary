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


def test_account_frames_share_unlocks_and_selection_across_characters(online):
    from app.main import app
    from app.database import get_session
    from app.models import BestiaryProgress, Creature
    other = online.post('/characters', headers=headers(), json={'name': 'Other Alice'}).json()['id']
    with next(app.dependency_overrides[get_session]()) as session:
        for i in range(5):
            session.add(Creature(id=100+i, name=f'Echo {i}', kills_required=5, charm_points=5))
            session.add(BestiaryProgress(character_id=other, creature_id=100+i, kills=5, echo_warden_completed=True))
        session.commit()
    path='/online/appearance'
    assert online.patch(path, headers=headers(), json={'frame_id':'echo'}).json()['selected']=='echo'
    assert online.get('/online/characters/1/frames', headers=headers()).json()['selected']=='echo'
    assert online.get(f'/online/characters/{other}/frames', headers=headers()).json()['selected']=='echo'
    assert online.get(path, headers=headers('bob')).json()['selected'] is None
    assert online.patch(path, headers=headers('bob'), json={'frame_id':'echo'}).status_code==422
    online.patch(f'/characters/{other}/bestiary/100', headers=headers(), json={'kills':5,'echo_warden_completed':False})
    assert online.get(path, headers=headers()).json()['selected'] is None


def test_legacy_character_frame_is_preserved_but_badge_consent_is_not_expanded(online):
    from app.main import app
    from app.database import get_session
    from app.models import Character
    with next(app.dependency_overrides[get_session]()) as session:
        char=session.get(Character,1);char.frame_id='classic';char.badges_public=True
        session.add(char);session.commit()
    record=online.get('/online/appearance',headers=headers()).json()
    assert record['selected']=='classic'
    assert record['badges_public'] is False
    assert online.patch('/online/appearance',headers=headers(),json={'frame_id':None}).json()['selected'] is None
    assert online.get('/online/appearance',headers=headers()).json()['selected'] is None
