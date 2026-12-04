import pytest
from sqlmodel import Session, SQLModel, create_engine, select
from app.models import Character, Creature, BestiaryProgress, HuntObjective, WeeklyHuntTarget, PawFurProgress
from app.services.hunt_planner import HuntSpot, SpotCreature
from app.services.personalized_hunts import personalized_hunt_plan

@pytest.fixture
def setup(monkeypatch):
    from app.services import hunt_planner
    def spot(slug, names, level='50+', tags=(), confidence='alta', source='TibiaWiki: fixture'):
        return HuntSpot(slug, slug, 'Fixture location', level, 'Fixture access', tags, confidence, source,
                        tuple(SpotCreature(name, 'alta') for name in names))
    monkeypatch.setattr(hunt_planner, 'HUNT_SPOTS', (
        spot('combo', ['Nightmare', 'Nightmare Scion', 'Dragon']),
        spot('single', ['Dragon']),
        spot('high', ['Nightmare', 'Nightmare Scion', 'Dragon'], '250+ em equipe', ('team',)),
        spot('mage', ['Nightmare', 'Dragon'], tags=('mage',)),
        spot('seasonal', ['Dragon'], tags=('evento sazonal',)),
        spot('unknown-level', ['Dragon'], 'Variável'),
        spot('weak-source', ['Dragon'], source='Base curada beta'),
        spot('low-confidence', ['Dragon'], confidence='baixa'),
    ))
    engine=create_engine('sqlite://')
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        char=Character(id=1,name='Tester',level=100,vocation='Elite Knight')
        s.add_all([char, Character(id=2,name='Other'),
            Creature(id=1,name='Nightmare',kills_required=1000,charm_points=25),
            Creature(id=2,name='Nightmare Scion',kills_required=1000,charm_points=25),
            Creature(id=3,name='Dragon',kills_required=1000,charm_points=25),
            BestiaryProgress(character_id=1,creature_id=1,kills=1200),
            BestiaryProgress(character_id=1,creature_id=2,kills=990),
            WeeklyHuntTarget(character_id=1,creature_id=1),
            HuntObjective(character_id=1,creature_id=2),
            PawFurProgress(character_id=1,task_slug='nightmare',kills=350,active=True)])
        s.commit()
        yield s,char

def test_combines_personal_objectives_without_counting_task_twice(setup):
    s,char=setup
    data=personalized_hunt_plan(s,char)
    best=data['spots'][0]
    assert best['slug']=='combo'
    assert best['useful_creatures_count']==2
    assert best['useful_charm_points']==50
    assert best['weekly_targets_count']==1
    assert best['favorite_count']==1
    assert best['paw_tasks']==[{'slug':'nightmare','name':'Nightmare','remaining_kills':50}]
    assert [row['paw_tasks'] for row in best['creatures'][:2]]==[['Nightmare'],['Nightmare']]
    assert best['creatures'][0]['remaining_kills']==0
    assert '2 bestiários pendentes' in best['reason']
    assert data['summary']['active_paw_tasks']==1
    assert {row['slug'] for row in data['spots']}=={'combo','single','high','mage','unknown-level'}

def test_filters_do_not_claim_unknown_profile_is_safe(setup):
    s,char=setup
    data=personalized_hunt_plan(s,char,within_level=True,vocation_only=True,include_seasonal=True)
    assert {row['slug'] for row in data['spots']}=={'combo','single','seasonal','unknown-level'}
    assert data['summary']['seasonal_spots']==1
    unknown=next(row for row in data['spots'] if row['slug']=='unknown-level')
    assert unknown['estimated_min_level'] is None and unknown['vocation_fit']=='unknown'
    char.level=0;char.vocation=None;s.commit()
    data=personalized_hunt_plan(s,char,within_level=True,vocation_only=True)
    assert {'high','mage'} <= {row['slug'] for row in data['spots']}
    assert all(row['vocation_fit']=='unknown' for row in data['spots'])

def test_character_isolation_and_completed_inactive_tasks(setup):
    s,char=setup
    other=personalized_hunt_plan(s,s.get(Character,2))
    assert other['summary']['weekly_targets']==other['summary']['active_paw_tasks']==0
    assert all(not row['favorite_count'] for row in other['spots'])
    task=s.exec(select(PawFurProgress)).first();task.kills=400;s.add(task);s.commit()
    assert personalized_hunt_plan(s,char)['summary']['active_paw_tasks']==0
    task.kills=20;task.active=False;s.add(task);s.commit()
    assert personalized_hunt_plan(s,char)['summary']['active_paw_tasks']==0

def test_completed_bestiaries_only_keep_active_task_or_weekly_spots(setup):
    s,char=setup
    s.add(BestiaryProgress(character_id=1,creature_id=3,kills=1000))
    row=s.exec(select(BestiaryProgress).where(BestiaryProgress.creature_id==2)).first()
    row.kills=1000;s.add(row);s.commit()
    data=personalized_hunt_plan(s,char)
    assert {spot['slug'] for spot in data['spots']}=={'combo','high','mage'}
    assert all(spot['useful_creatures_count']==0 for spot in data['spots'])
    assert all(spot['useful_charm_points']==0 for spot in data['spots'])
