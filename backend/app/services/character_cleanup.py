from sqlalchemy import delete
from app.models import (QuestProgress,BossObjective, DailyGoalRule, ItemMarketPrice, ChallengeParticipant, WeeklyHuntTarget,
                        HuntObjective, CharacterGoal, ProgressChange, SnapshotImport, BestiaryProgress,
                        BestiaryUpdate, BosstiaryProgress, HuntImport, PawFurProgress)

CHARACTER_DATA_MODELS=(QuestProgress,BossObjective,DailyGoalRule,ItemMarketPrice,ChallengeParticipant,WeeklyHuntTarget,
                      HuntObjective,CharacterGoal,ProgressChange,SnapshotImport,BestiaryProgress,
                      BestiaryUpdate,BosstiaryProgress,HuntImport,PawFurProgress)


def delete_character_records(session,ids):
    if not ids:
        return
    for model in CHARACTER_DATA_MODELS:
        session.execute(delete(model).where(model.character_id.in_(ids)))
