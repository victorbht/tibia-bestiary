"""Self-service account deletion with a durable, retryable completion queue."""
from app.models.live_monitor import LiveMonitorPreference
import asyncio
import logging
from urllib.parse import quote
from sqlalchemy import delete, update
from sqlmodel import Session, select
from app.database import begin_character_write
from app.models import (MarketCollector,AccountAppearance,SharedMarketQuote,AccountDeletion, Character, GuildMember, CommunityChallenge, ChallengeParticipant,
                        SnapshotImport, WeeklyReminder)
from app.services import online_auth

logger = logging.getLogger(__name__)


def request_deletion(session: Session, owner_id: str, email: str):
    begin_character_write(session)
    if session.get(AccountDeletion, owner_id) is None:
        session.add(AccountDeletion(owner_id=owner_id))
    session.execute(delete(LiveMonitorPreference).where(LiveMonitorPreference.owner_id==owner_id))
    session.execute(update(MarketCollector).where(MarketCollector.created_by==owner_id).values(active=False,created_by=None))
    from app.models import MarketQuoteReport,MarketQuoteModeration
    session.execute(delete(MarketQuoteReport).where(MarketQuoteReport.owner_id==owner_id))
    session.execute(update(MarketQuoteReport).where(MarketQuoteReport.resolved_by==owner_id).values(resolved_by=None))
    session.execute(update(MarketQuoteModeration).where(MarketQuoteModeration.actor_id==owner_id).values(actor_id=None))
    from app.models import AccountOnboarding
    session.execute(delete(AccountOnboarding).where(AccountOnboarding.owner_id==owner_id))
    session.execute(delete(AccountAppearance).where(AccountAppearance.owner_id==owner_id))
    session.execute(delete(SharedMarketQuote).where(SharedMarketQuote.owner_id==owner_id))
    from app.models.stamina import StaminaDelivery,PushDevice,CharacterStamina
    device_ids=select(PushDevice.id).where(PushDevice.owner_id==owner_id)
    session.execute(delete(StaminaDelivery).where(StaminaDelivery.device_id.in_(device_ids)))
    session.execute(delete(PushDevice).where(PushDevice.owner_id==owner_id))
    session.execute(update(CharacterStamina).where(CharacterStamina.character_id.in_(select(Character.id).where(Character.owner_id==owner_id))).values(notifications_enabled=False))
    # Block access and sharing immediately, even if the provider is temporarily unavailable.
    session.execute(update(Character).where(Character.owner_id == owner_id).values(guild_public=False,badges_public=False))
    session.execute(delete(GuildMember).where(GuildMember.email == email))
    session.execute(update(CommunityChallenge).where(CommunityChallenge.owner_id == owner_id)
                    .values(cancelled=True, owner_id='deleted-account', title='Desafio encerrado · conta excluída'))
    from app.models import WorldBoardReport, WorldBoardConfirmation
    session.execute(update(WorldBoardReport).where(WorldBoardReport.owner_id == owner_id).values(owner_id=None,character_id=None,author_name='Conta excluída'))
    session.execute(update(WorldBoardConfirmation).where(WorldBoardConfirmation.owner_id == owner_id).values(owner_id=None,character_id=None,author_name='Conta excluída',revoked=True))
    session.commit()


def complete_deletion(engine, owner_id: str) -> bool:
    with Session(engine) as session:
        if session.get(AccountDeletion, owner_id) is None:
            return True
    try:
        online_auth.provider_request('DELETE', f'admin/users/{quote(owner_id,safe="")}', admin=True,
                                     payload={'should_soft_delete':False}, allow_not_found=True)
    except Exception:
        # Retain the queue entry and personal data until identity deletion can be retried.
        # Do not log tokens, email addresses, provider response bodies, or the user's id.
        logger.warning('Account deletion pending: authentication provider unavailable')
        return False
    try:
        with Session(engine) as session:
            begin_character_write(session)
            if session.get(AccountDeletion,owner_id) is None:
                return True
            from app.services.character_cleanup import delete_character_records
            ids=list(session.exec(select(Character.id).where(Character.owner_id==owner_id)).all())
            delete_character_records(session,ids)
            session.execute(delete(ChallengeParticipant).where(ChallengeParticipant.owner_id==owner_id))
            session.execute(delete(SnapshotImport).where(SnapshotImport.owner_id==owner_id))
            session.execute(delete(WeeklyReminder).where(WeeklyReminder.owner_id==owner_id))
            session.execute(delete(Character).where(Character.owner_id==owner_id))
            session.execute(delete(AccountDeletion).where(AccountDeletion.owner_id==owner_id))
            session.commit()
        return True
    except Exception:
        # Identity deletion is idempotent (404 is accepted); the durable entry survives DB failure.
        logger.warning('Account deletion pending: local purge will be retried')
        return False


def process_pending(engine):
    with Session(engine) as session:
        ids=list(session.exec(select(AccountDeletion.owner_id).order_by(AccountDeletion.created_at).limit(5)).all())
    for owner_id in ids:
        complete_deletion(engine,owner_id)


async def deletion_worker(engine):
    while True:
        try:
            await asyncio.to_thread(process_pending,engine)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.warning('Account deletion queue will be retried')
        await asyncio.sleep(60)
