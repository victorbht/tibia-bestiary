"""Account-scoped guidance. Completion comes from saved, owned records only."""
from sqlmodel import select
from sqlalchemy import or_
from app.models import(AccountOnboarding,Character,HuntImport,SnapshotImport,BestiaryProgress,BosstiaryProgress,HuntObjective,BossObjective,WeeklyHuntTarget,PawFurProgress,QuestProgress,CharacterGoal)


def activate_first_character(session,owner_id):
    if not owner_id or session.get(AccountOnboarding,owner_id)is not None:return
    if session.exec(select(Character.id).where(Character.owner_id==owner_id).limit(1)).first()is None:
        session.add(AccountOnboarding(owner_id=owner_id))


def state(session,owner_id):
    record=session.get(AccountOnboarding,owner_id)
    characters=session.exec(select(Character).where(Character.owner_id==owner_id)).all()
    ids=[c.id for c in characters]
    def exists(model,*conditions):
        return bool(ids)and session.exec(select(model.character_id).where(model.character_id.in_(ids),*conditions).limit(1)).first()is not None
    progress=exists(HuntImport)or exists(SnapshotImport)or exists(BestiaryProgress,or_(BestiaryProgress.kills>0,BestiaryProgress.echo_warden_completed==True,BestiaryProgress.animus_mastery==True))or exists(BosstiaryProgress,BosstiaryProgress.kills>0)
    from app.services.paw_fur_service import PAW_FUR_TASKS
    goal=exists(HuntObjective)or exists(BossObjective)or exists(WeeklyHuntTarget)or exists(PawFurProgress,PawFurProgress.active==True,PawFurProgress.task_slug.in_([task.slug for task in PAW_FUR_TASKS]))or exists(CharacterGoal,or_(CharacterGoal.daily_valid_kills>0,CharacterGoal.weekly_valid_kills>0))
    if not goal:
        from app.services.quest_catalog import BY_SLUG
        goal=exists(QuestProgress,QuestProgress.quest_slug.in_(list(BY_SLUG)),QuestProgress.status.in_(['in_progress','completed']))
    if not goal:
        from app.services.character_cosmetics import saved_rewards
        goal=any(any(r.get('status')in ('wanted','in_progress')for r in saved_rewards(c).values())or bool((c.equipment or{}).get('upgrade_plans'))for c in characters)
    steps=[{'id':'character','done':bool(ids)},{'id':'progress','done':bool(progress)},{'id':'goal','done':bool(goal)}]
    mode=('completed'if record.completed_at else'dismissed'if record.dismissed else'active')if record else'available'
    return {'mode':mode,'revision':record.revision if record else 0,'steps':steps,'finished':all(r['done']for r in steps),'completed_at':record.completed_at if record else None}
