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


from datetime import datetime, timedelta, timezone
from app.models import HuntImport, BestiaryUpdate
from app.services.hunt_performance import personal_performance


def add_sample(session, spot, number, *, character_id=1, seconds=1800, raw=1000, profit=100, creature='Nightmare Scion', creature_id=2, kills=4, previous=0):
    stamp=datetime(2026,12,1,tzinfo=timezone.utc)+timedelta(hours=number)
    report=f'Raw XP Gain: {raw}\nBalance: {profit}\nKilled Monsters:\n  {kills}x {creature}'
    hunt=HuntImport(character_id=character_id,spot_slug=spot,raw_text=report,content_hash=f'{spot}:{number}:{character_id}',duration_seconds=seconds,created_at=stamp)
    session.add(hunt)
    session.add(BestiaryUpdate(character_id=character_id,creature_id=creature_id,previous_kills=previous,new_kills=previous+kills,difference=kills,source='hunt_analyser',created_at=stamp-timedelta(seconds=1)))
    session.commit()
    return hunt


def test_performance_is_weighted_limited_and_private(setup):
    s,char=setup
    for number in range(12):
        add_sample(s,'single',number,seconds=3600 if number==11 else 1800,raw=6000 if number==11 else 1000)
    for number in range(20,34):
        add_sample(s,'single',number,character_id=2,raw=9999999)
    data=personal_performance(s,char.id,{'single':{2}})['single']
    assert data['sessions']==10 and len(data['samples'])==10
    assert data['raw_xp_gain']['total']==15000  # newest 10 of this character, not other owner's samples
    assert data['raw_xp_gain']['duration_seconds']==19800
    assert data['raw_xp_gain']['per_hour']==round(15000*3600/19800)
    assert data['pending_valid_kills']['total']==40
    assert len({row['id'] for row in data['samples']})==10


def test_goal_ranking_preserves_profile_and_untested_options(setup):
    s,char=setup
    for number in range(3):
        add_sample(s,'single',number,raw=10000,profit=-100)
        add_sample(s,'combo',10+number,raw=1000,profit=500,kills=2)
        add_sample(s,'high',20+number,raw=999999,profit=99999,kills=100)
    xp=personalized_hunt_plan(s,char,goal='xp')
    assert xp['spots'][0]['slug']=='single'
    profit=personalized_hunt_plan(s,char,goal='profit')
    assert profit['spots'][0]['slug']=='combo'
    bestiary=personalized_hunt_plan(s,char)
    # The single spot contains only Dragon, so Scion kills from the path cannot boost its Bestiary ranking.
    assert bestiary['spots'][0]['slug']=='combo'
    high=next(row for row in xp['spots'] if row['slug']=='high')
    assert high['above_level'] and xp['spots'].index(high)>0
    untested=personalized_hunt_plan(s,char,goal='xp',history_filter='untested')
    assert untested['spots'] and all(row['performance'] is None for row in untested['spots'])
    assert 'unknown-level' in {row['slug'] for row in untested['spots']}


def test_small_missing_and_zero_duration_samples_never_fake_zero_or_order(setup):
    s,char=setup
    for number in range(2):add_sample(s,'single',number,raw=999999)
    data=personalized_hunt_plan(s,char,goal='xp')
    single=next(row for row in data['spots'] if row['slug']=='single')
    assert not single['history_ranking_ready'] and single['performance']['sessions']==2
    assert data['spots'][0]['slug']=='combo'
    missing=HuntImport(character_id=1,spot_slug='single',raw_text='Killed Monsters:\n  1x nightmare scion',content_hash='missing',duration_seconds=0,created_at=datetime(2026,12,3,tzinfo=timezone.utc))
    s.add(missing);s.commit()
    data=personalized_hunt_plan(s,char,goal='xp')
    single=next(row for row in data['spots'] if row['slug']=='single')
    assert single['performance']['raw_xp_gain']['known_sessions']==2 and not single['history_ranking_ready']
    assert single['performance']['samples'][0]['raw_xp_gain'] is None


def test_completed_species_stop_contributing_to_bestiary_order_but_keep_observed_stats(setup):
    s,char=setup
    for number in range(3):add_sample(s,'combo',number,kills=10)
    before=personalized_hunt_plan(s,char)['spots'][0]['performance']
    assert before['pending_valid_kills']['per_hour']==20
    progress=s.exec(select(BestiaryProgress).where(BestiaryProgress.character_id==1,BestiaryProgress.creature_id==2)).one()
    progress.kills=1000;s.add(progress);s.commit()
    combo=next(row for row in personalized_hunt_plan(s,char)['spots'] if row['slug']=='combo')
    assert combo['performance']['pending_valid_kills']['per_hour']==0
    assert combo['performance']['valid_kills']['per_hour']==20
    # XP and profit goals also allow a respawn after every bestiary there is complete.
    s.add(BestiaryProgress(character_id=1,creature_id=3,kills=1000));s.commit()
    assert 'single' not in {row['slug'] for row in personalized_hunt_plan(s,char)['spots']}
    assert 'single' in {row['slug'] for row in personalized_hunt_plan(s,char,goal='xp')['spots']}
