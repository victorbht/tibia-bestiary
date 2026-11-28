from test_online import online, headers
from app.main import app
from app.database import get_session
from app.models.item_npc_value import ItemNpcValue
from app.services.delivery_tasks import DELIVERY_TASKS
from app.services.item_relevance import item_relevance, _canonical_name
from app.services.item_market import item_npc_values, _is_npc_sale_only


def test_complete_pdf_catalogue_and_reference_ranges():
    assert len(DELIVERY_TASKS) == 502
    assert len({_canonical_name(name) for name in DELIVERY_TASKS}) == 502
    assert sum(low is None for low, high in DELIVERY_TASKS.values()) == 13
    for name, (minimum, maximum) in DELIVERY_TASKS.items():
        weekly = next(tag for tag in item_relevance('an ' + name.upper()) if tag['key'] == 'weekly_task')
        assert weekly['quantity_min'] == minimum
        assert weekly['quantity_max'] == maximum
        if minimum is None:
            assert maximum is None
            assert 'não informada' in weekly['detail']
        else:
            assert 0 < minimum <= maximum
            assert f'{minimum}–{maximum}' in weekly['detail']
    assert DELIVERY_TASKS['Basalt Fetish'] == (50, 100)
    assert DELIVERY_TASKS['Werebear Fur'] == (100, 200)
    assert DELIVERY_TASKS['Lump of Earth'] == (250, 500)
    assert DELIVERY_TASKS['Book Page'] == (250, 500)


def test_cached_sale_only_flags_never_override_delivery_tasks(online):
    with next(app.dependency_overrides[get_session]()) as session:
        session.add_all([ItemNpcValue(item_name=_canonical_name(name), display_name=name, npc_value=150,
            buyers_json='["Yasir"]', npc_sale_only=True) for name in DELIVERY_TASKS])
        session.commit()
        values = item_npc_values(session, list(DELIVERY_TASKS))
        assert len(values) == 502
        assert all(value['npc_sale_only'] is False for value in values.values())
        assert all(value['unit_npc_value'] == 150 for value in values.values())
        assert all(value['npc_buyers'] == ['Yasir'] for value in values.values())
    assert not _is_npc_sale_only('basalt fetish', 'Creature Products', '', ['Yasir'])


def test_preview_history_and_tracker_share_task_protection_and_quantities(online):
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(ItemNpcValue(item_name='werebear fur', display_name='Werebear Fur', npc_value=185,
            buyers_json='["Yasir"]', npc_sale_only=True))
        session.commit()
    base = '/characters/1/hunt-analyser'
    text = 'Killed Monsters:\n1x dragon\nLooted Items:\n12x a werebear fur'
    preview = online.post(base + '/preview', headers=headers(), json={'text': text}).json()['loot_items'][0]
    assert preview['npc_sale_only'] is False
    weekly = next(tag for tag in preview['relevance'] if tag['key'] == 'weekly_task')
    assert weekly['quantity_min'] == 100 and weekly['quantity_max'] == 200
    assert online.post(base + '/import', headers=headers(), json={'text': text}).status_code == 200
    history = online.get(base + '/imports', headers=headers()).json()[0]
    assert history['loot_items'][0]['npc_sale_only'] is False
    tracker = online.get(base + '/loot-items', headers=headers()).json()
    assert tracker['summary']['npc_sale_only_item_types'] == 0
    assert tracker['summary']['npc_sale_only_value'] == 0
    assert tracker['summary']['relevant_item_types'] == 1
    assert tracker['items'][0]['total_npc_value'] == 2220


def test_items_can_have_delivery_and_imbuement_tags_together():
    tags = item_relevance('a Wyrm Scale')
    assert {tag['key'] for tag in tags} == {'weekly_task', 'imbuement'}
    weekly = next(tag for tag in tags if tag['key'] == 'weekly_task')
    assert weekly['quantity_min'] is None and weekly['quantity_max'] is None
    assert item_relevance('a gold coin') == []
