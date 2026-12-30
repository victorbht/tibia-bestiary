from datetime import datetime, timedelta, timezone
from sqlalchemy import event
from test_online import online, headers
from test_weekly_performance import insert
from app.database import get_session
from app.main import app
from app.models import Creature, Boss
from app.services.hunt_analyser import ParsedKill
from app.services.hunt_history import _creature_highlights


def test_highlights_group_species_sort_kills_and_count_remainder():
    dragon = Creature(name='Dragon', image_url='https://example.invalid/dragon.png')
    scarlett = Boss(name='Scarlett Etzel', image_url='https://example.invalid/scarlett.png')
    result = _creature_highlights([
        ParsedKill('Dragon', 6), ParsedKill(' dragon ', 7), ParsedKill('Scarlett Etzel', 20),
        ParsedKill('Rat', 5), ParsedKill('Bear', 5), ParsedKill('Bug', 2), ParsedKill('Spider', 1),
        ParsedKill('Zero kills', 0),
    ], {'dragon': dragon}, {'scarlett etzel': scarlett})
    assert [(c['name'], c['kills']) for c in result['top_creatures']] == [('Scarlett Etzel', 20), ('Dragon', 13), ('Bear', 5)]
    assert result['top_creatures'][0]['catalog'] == 'bosstiary'
    assert result['top_creatures'][1]['image_url'] == dragon.image_url
    assert result['top_creatures'][2]['image_url'] is None
    assert result['additional_creatures'] == 3
    assert _creature_highlights([], {}, {}) == {'top_creatures': [], 'additional_creatures': 0}


def test_paginated_history_includes_highlights_without_fetching_each_detail(online):
    with next(app.dependency_overrides[get_session]()) as session:
        dragon = session.get(Creature, 1)
        dragon.image_url = 'https://example.invalid/dragon.png'
        session.add(dragon)
        session.commit()
    report = 'Killed Monsters:\n100x dragon\n20x scarlett etzel\n10x rat\n9x bear\n8x minotaur\n7x spider'
    saved = online.post('/characters/1/hunt-analyser/import', headers=headers(), json={'text': report})
    assert saved.status_code == 200, saved.text
    response = online.get('/characters/1/hunt-analyser/history', headers=headers())
    assert response.status_code == 200, response.text
    row = response.json()['items'][0]
    assert [(c['name'], c['kills']) for c in row['top_creatures']] == [('Dragon', 100), ('Scarlett Etzel', 20), ('rat', 10)]
    assert row['top_creatures'][0]['image_url'] == 'https://example.invalid/dragon.png'
    assert row['additional_creatures'] == 3
    assert row['summary']['total_kills'] == 154
    assert 'raw_text' not in row and 'items' not in row
    assert online.get('/characters/1/hunt-analyser/history', headers=headers('bob')).status_code == 404


def test_history_query_count_does_not_grow_with_the_page_size(online):
    with next(app.dependency_overrides[get_session]()) as session:
        for i in range(12):
            insert(session, 1, datetime(2026, 12, 8, 12, tzinfo=timezone.utc)+timedelta(minutes=i), 1, 60, 100, 0, previous=i)
        session.commit()
        engine = session.get_bind()
    counts = []
    def record(*args):
        counts.append(1)
    event.listen(engine, 'before_cursor_execute', record)
    try:
        small = online.get('/characters/1/hunt-analyser/history?page_size=1', headers=headers())
        small_queries = len(counts)
        counts.clear()
        large = online.get('/characters/1/hunt-analyser/history?page_size=25', headers=headers())
        assert small.status_code == large.status_code == 200
        assert len(large.json()['items']) == 12
        assert len(counts) == small_queries
    finally:
        event.remove(engine, 'before_cursor_execute', record)
