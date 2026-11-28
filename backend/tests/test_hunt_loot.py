import pytest
from sqlmodel import select
from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models import HuntImport, ProgressChange

TEXT = 'Session data: From 2026-11-28, 10:00:00 to 2026-11-28, 10:10:00\nKilled Monsters:\n 10x dragon\nLooted Items:\n 100x a gold coin\n 2x a dragon ham'
BASE = '/characters/1/hunt-analyser'


def imported(client, **extra):
    result = client.post(BASE + '/import', headers=headers(), json={'text': TEXT, **extra})
    assert result.status_code == 200, result.text
    return client.get(BASE + '/imports', headers=headers()).json()[0]['id']


def test_preview_edits_preserve_original_counts_and_duplicate_protection(online):
    hunt_id = imported(online, loot_adjustments=[{'name': 'gold coin', 'amount': 70}, {'name': 'a dragon ham', 'amount': 0}])
    detail = online.get(f'{BASE}/imports/{hunt_id}', headers=headers()).json()
    assert [(row['name'], row['amount']) for row in detail['loot_items']] == [('a gold coin', 70)]
    assert detail['summary']['collected_gold'] == 70
    assert online.post(BASE + '/import', headers=headers(), json={'text': TEXT}).status_code == 409
    with next(app.dependency_overrides[get_session]()) as session:
        assert session.get(HuntImport, hunt_id).raw_text == TEXT
    later = TEXT.replace('10:10:00', '10:20:00').replace('10x dragon', '15x dragon').replace('100x a gold coin', '150x a gold coin').replace('2x a dragon ham', '3x a dragon ham')
    preview = online.post(BASE + '/preview', headers=headers(), json={'text': later}).json()
    assert {row['name']: row['amount'] for row in preview['loot_items']} == {'a dragon ham': 1, 'a gold coin': 50}


def test_history_edits_empty_loot_updates_statistics_without_changing_kills(online):
    hunt_id = imported(online)
    response = online.patch(f'{BASE}/imports/{hunt_id}/loot-items', headers=headers(), json={'updates': [{'name': 'a gold coin', 'amount': 0}, {'name': 'dragon ham', 'amount': 0}]})
    assert response.status_code == 200, response.text
    assert response.json()['loot_items'] == []
    assert response.json()['summary']['collected_gold'] == 0
    assert online.get(BASE + '/loot-items', headers=headers()).json()['items'] == []
    assert online.get('/characters/1/bestiary', headers=headers()).json()['items'][0]['kills'] == 10
    with next(app.dependency_overrides[get_session]()) as session:
        event = session.exec(select(ProgressChange).where(ProgressChange.title == 'Correção de itens da hunt')).one()
        import json
        change = json.loads(event.changes_json)[0]
        assert change['before'] is not None
        assert change['before']['raw_text'] == TEXT


@pytest.mark.parametrize('updates', [[{'name': 'not in loot', 'amount': 4}], [{'name': 'gold coin', 'amount': 1}, {'name': 'a gold coin', 'amount': 2}]])
def test_invalid_items_are_rejected_atomically(online, updates):
    response = online.post(BASE + '/import', headers=headers(), json={'text': TEXT, 'loot_adjustments': updates})
    assert response.status_code == 400
    assert online.get(BASE + '/imports', headers=headers()).json() == []
    assert online.get('/characters/1/bestiary', headers=headers()).json()['items'][0]['kills'] == 0


@pytest.mark.parametrize('amount', [-1, 1.2, True, '10', 1000000001])
def test_item_quantities_are_strict_nonnegative_integers(online, amount):
    response = online.post(BASE + '/import', headers=headers(), json={'text': TEXT, 'loot_adjustments': [{'name': 'gold coin', 'amount': amount}]})
    assert response.status_code == 422


def test_loot_edits_are_private_and_survive_creature_edits(online):
    hunt_id = imported(online)
    endpoint = f'{BASE}/imports/{hunt_id}/loot-items'
    assert online.patch(endpoint, headers=headers('bob'), json={'updates': [{'name': 'gold coin', 'amount': 20}]}).status_code == 404
    assert online.patch(endpoint, headers=headers(), json={'updates': [{'name': 'gold coin', 'amount': 20}]}).status_code == 200
    assert online.patch(f'{BASE}/imports/{hunt_id}/items', headers=headers(), json={'creature_id': 1, 'kills': 12}).status_code == 200
    assert online.get(f'{BASE}/imports/{hunt_id}', headers=headers()).json()['summary']['collected_gold'] == 20


def test_loot_edit_can_be_undone_without_removing_the_hunt(online):
    hunt_id = imported(online)
    online.patch(f'{BASE}/imports/{hunt_id}/loot-items', headers=headers(), json={'updates': [{'name': 'gold coin', 'amount': 3}]})
    with next(app.dependency_overrides[get_session]()) as session:
        event_id = session.exec(select(ProgressChange).where(ProgressChange.title == 'Correção de itens da hunt')).one().id
    result = online.post(f'/characters/1/changes/{event_id}/undo', headers=headers())
    assert result.status_code == 200, result.text
    detail = online.get(f'{BASE}/imports/{hunt_id}', headers=headers())
    assert detail.status_code == 200
    assert detail.json()['summary']['collected_gold'] == 100
    assert online.get('/characters/1/bestiary', headers=headers()).json()['items'][0]['kills'] == 10


def test_cached_prices_are_available_in_preview_and_json_import_edits(online):
    from app.models.item_npc_value import ItemNpcValue
    import json
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(ItemNpcValue(item_name='dragon ham', display_name='Dragon Ham', npc_value=10, buyers_json='["Test NPC"]'))
        session.commit()
    payload = json.dumps({'Killed Monsters': [{'Name': 'dragon', 'Kills': '2'}], 'Looted Items': [{'Name': 'a dragon ham', 'Amount': '5'}]})
    preview = online.post(BASE + '/preview', headers=headers(), json={'text': payload}).json()
    assert preview['loot_items'][0]['unit_npc_value'] == 10
    assert preview['loot_items'][0]['npc_buyers'] == ['Test NPC']
    result = online.post(BASE + '/import', headers=headers(), json={'text': payload, 'loot_adjustments': [{'name': 'dragon ham', 'amount': 3}]})
    assert result.status_code == 200, result.text
    tracker = online.get(BASE + '/loot-items', headers=headers()).json()
    assert tracker['items'][0]['total_amount'] == 3
    assert tracker['summary']['estimated_npc_value'] == 30


def test_equivalent_item_names_are_consolidated_for_editing_and_statistics(online):
    first = 'Killed Monsters:\n1x dragon\nLooted Items:\n2x a dragon ham\n3x dragon ham'
    preview = online.post(BASE + '/preview', headers=headers(), json={'text': first}).json()
    assert len(preview['loot_items']) == 1
    assert preview['loot_items'][0]['amount'] == 5
    assert online.post(BASE + '/import', headers=headers(), json={'text': first}).status_code == 200
    assert online.post(BASE + '/import', headers=headers(), json={'text': 'Killed Monsters:\n2x dragon\nLooted Items:\n1x Dragon Ham'}).status_code == 200
    tracker = online.get(BASE + '/loot-items', headers=headers()).json()
    assert len(tracker['items']) == 1
    assert tracker['items'][0]['total_amount'] == 6
    assert tracker['items'][0]['hunt_count'] == 2
