"""Market contributions deduplicated across characters, without rewarding price size."""
from datetime import timezone
from zoneinfo import ZoneInfo
from sqlmodel import select
from app.models import MarketObservation, SharedMarketQuote, Character
from app.services.market_quote_identity import blocked_ids
from app.services.item_catalog import NAMES


def market_progress(session,owner,character_id=None):
    query=select(MarketObservation).join(SharedMarketQuote,SharedMarketQuote.observation_id==MarketObservation.id).join(Character,Character.id==MarketObservation.character_id).where(Character.owner_id==owner,SharedMarketQuote.owner_id==owner,MarketObservation.cleared==False,SharedMarketQuote.id.not_in(blocked_ids(session,'community')))
    if character_id is not None:query=query.where(Character.id==character_id)
    contributions=set();days=set();assets=set()
    for row in session.exec(query).all():
        if row.item_name not in NAMES or row.buy_offer is None and row.sell_offer is None:continue
        stamp=row.created_at.replace(tzinfo=row.created_at.tzinfo or timezone.utc).astimezone(ZoneInfo('America/Sao_Paulo')).date()
        contributions.add((row.item_name,stamp));days.add(stamp);assets.add(row.item_name)
    return {'market_quotes':len(contributions),'market_days':len(days),'market_assets':len(assets)}
