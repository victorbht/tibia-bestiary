from test_online import online, headers
from app.database import get_session
from app.main import app
from app.models import BestiaryProgress, BosstiaryProgress, Creature


def seed(**values):
    with next(app.dependency_overrides[get_session]()) as session:
        for kind,rows in values.items():
            for row in rows:session.add((BestiaryProgress if kind=='bestiary' else BosstiaryProgress)(**row))
        session.commit()


def patch(client,kind,kills,**flags):
    return client.patch(f'/characters/1/{kind}/1',headers=headers(),json={'kills':kills,**flags})


def test_manual_completion_exact_total_includes_existing_echo_and_other_creatures(online):
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(Creature(id=2,name='Rat',kills_required=250,charm_points=5));session.commit()
    seed(bestiary=[{'character_id':1,'creature_id':1,'kills':990,'echo_warden_completed':True},
        {'character_id':1,'creature_id':2,'kills':250,'echo_warden_completed':True},
        {'character_id':2,'creature_id':1,'kills':1000}])
    result=patch(online,'bestiary',1000,echo_warden_completed=True)
    assert result.status_code==200,result.text
    reward=result.json()['completion_rewards'][0]
    assert reward['character_id']==1 and reward['character_name']=='Alice Char'
    assert reward['catalog']=='bestiary'and reward['completion_points']==25 and reward['other_points']==0
    assert reward['total_before']==17 and reward['total_after']==42
    assert reward['entries']==[{'id':1,'name':'Dragon','image_url':None,'points':25}]
    assert online.get('/characters/1/bestiary',headers=headers()).json()['total_charm_points']==42
    assert patch(online,'bestiary',1100).json()['completion_rewards']==[]
    assert online.get('/characters/1/bestiary',headers=headers()).json().get('completion_rewards')is None
    assert online.patch('/characters/1/bestiary/1',headers=headers('bob'),json={'kills':1000}).status_code==404


def test_echo_only_and_rollback_do_not_celebrate_and_mixed_adjustment_is_explicit(online):
    assert patch(online,'bestiary',990,echo_warden_completed=True).json()['completion_rewards']==[]
    reward=patch(online,'bestiary',1000,echo_warden_completed=False).json()['completion_rewards'][0]
    assert reward['total_before']==10 and reward['total_after']==25
    assert reward['completion_points']==25 and reward['other_points']==-10
    assert patch(online,'bestiary',900).json()['completion_rewards']==[]
    assert patch(online,'bestiary',-1).status_code==422


def test_boss_only_final_stage_celebrates_and_uses_remaining_reward_not_all_points(online):
    assert patch(online,'bosstiary',5).json()['completion_rewards']==[]
    assert patch(online,'bosstiary',59).json()['completion_rewards']==[]
    reward=patch(online,'bosstiary',60).json()['completion_rewards'][0]
    assert reward['catalog']=='bosstiary' and reward['total_before']==40 and reward['total_after']==100
    assert reward['completion_points']==60 and reward['entries'][0]['points']==60
    assert patch(online,'bosstiary',61).json()['completion_rewards']==[]
    assert patch(online,'bosstiary',0).json()['completion_rewards']==[]


def test_hunt_groups_completions_and_counts_boss_reward_separately_without_duplicates(online):
    with next(app.dependency_overrides[get_session]()) as session:
        session.add(Creature(id=2,name='Bear',kills_required=250,charm_points=5));session.commit()
    seed(bestiary=[{'character_id':1,'creature_id':1,'kills':999},{'character_id':1,'creature_id':2,'kills':249}],
         bosstiary=[{'character_id':1,'boss_id':1,'kills':59}])
    body={'text':'Killed Monsters:\n 1x dragon\n 1x bear\n 1x Scarlett Etzel'}
    response=online.post('/characters/1/hunt-analyser/import',headers=headers(),json=body)
    assert response.status_code==200,response.text
    rewards={row['catalog']:row for row in response.json()['completion_rewards']}
    assert rewards['bestiary']['completion_points']==30 and len(rewards['bestiary']['entries'])==2
    assert rewards['bestiary']['total_after']==30 and rewards['bosstiary']['total_after']==100
    assert rewards['bosstiary']['completion_points']==60
    assert rewards['bestiary']['event_id']==rewards['bosstiary']['event_id']
    assert online.post('/characters/1/hunt-analyser/import',headers=headers(),json=body).status_code==409
    # A preview is never a confirmed reward.
    preview=online.post('/characters/1/hunt-analyser/preview',headers=headers(),json=body)
    assert preview.status_code==200 and 'completion_rewards'not in preview.json()
