"""Advisory price checks against recent same-item, same-world observations."""
from datetime import timezone, timedelta
from statistics import median
from sqlalchemy import or_
from sqlmodel import select, func
from app.models import Character, MarketObservation, SharedMarketQuote
from app.services.online_auth import online_enabled

WINDOW_DAYS = 30
SAMPLE_LIMIT = 5
FACTOR = 3


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def review_quote(session, character, payload, item_key, original=None):
    observed = utc(payload.observed_at)
    own = Character.owner_id == character.owner_id if character.owner_id else Character.id == character.id
    visible = or_(own, MarketObservation.id.in_(select(SharedMarketQuote.observation_id))) if online_enabled() else own
    query = select(MarketObservation).join(Character, Character.id == MarketObservation.character_id).where(
        visible, MarketObservation.cleared == False, MarketObservation.item_name == item_key,
        func.lower(MarketObservation.world) == ' '.join(payload.world.split()).lower(),
        MarketObservation.observed_at <= observed,
        MarketObservation.observed_at >= observed - timedelta(days=WINDOW_DAYS))
    if original is not None:
        query = query.where(MarketObservation.id != original.id)
    rows = session.exec(query.order_by(MarketObservation.observed_at.desc(), MarketObservation.id.desc()).limit(50)).all()
    same_identity = original is not None and original.item_name == item_key and (original.world or '').lower() == ' '.join(payload.world.split()).lower()
    warnings = []
    for side, label in (('buy_offer', 'Compra'), ('sell_offer', 'Venda')):
        value = getattr(payload, side)
        if value is None or same_identity and value == getattr(original, side):
            continue
        samples = [row for row in rows if getattr(row, side) is not None and getattr(row, side) > 0][:SAMPLE_LIMIT]
        if not samples:
            continue
        reference = median(getattr(row, side) for row in samples)
        if value >= reference * FACTOR or value * FACTOR <= reference:
            warnings.append({'side': side, 'label': label, 'value': value, 'reference': reference,
                'percent': round((value / reference - 1) * 100, 2), 'samples': len(samples),
                'latest_at': utc(samples[0].observed_at).isoformat(),
                'oldest_at': utc(samples[-1].observed_at).isoformat()})
    return {'warnings': warnings, 'window_days': WINDOW_DAYS, 'sample_limit': SAMPLE_LIMIT,
            'factor': FACTOR, 'method': 'median_recent_same_item_world',
            'message': 'Confira os valores: a diferença pode ser real ou um erro de digitação.' if warnings else None}
