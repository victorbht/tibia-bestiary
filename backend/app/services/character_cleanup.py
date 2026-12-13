from sqlalchemy import delete, update
from app.models import (MarketCaptureReceipt,CharacterStamina,StaminaDelivery,SharedMarketQuote,CharacterPlanning,MarketObservation,QuestProgress,BossObjective, DailyGoalRule, ItemMarketPrice, ChallengeParticipant, WeeklyHuntTarget,
                        HuntObjective, CharacterGoal, ProgressChange, SnapshotImport, BestiaryProgress,
                        BestiaryUpdate, BosstiaryProgress, HuntImport, PawFurProgress)

CHARACTER_DATA_MODELS=(MarketCaptureReceipt,StaminaDelivery,CharacterStamina,SharedMarketQuote,CharacterPlanning,MarketObservation,QuestProgress,BossObjective,DailyGoalRule,ItemMarketPrice,ChallengeParticipant,WeeklyHuntTarget,
                      HuntObjective,CharacterGoal,ProgressChange,SnapshotImport,BestiaryProgress,
                      BestiaryUpdate,BosstiaryProgress,HuntImport,PawFurProgress)


def delete_character_records(session,ids):
    if not ids:
        return
    from app.models import WorldBoardReport, WorldBoardConfirmation
    session.execute(update(WorldBoardReport).where(WorldBoardReport.character_id.in_(ids)).values(character_id=None))
    session.execute(update(WorldBoardConfirmation).where(WorldBoardConfirmation.character_id.in_(ids)).values(character_id=None))
    for model in CHARACTER_DATA_MODELS:
        session.execute(delete(model).where(model.character_id.in_(ids)))
