from app.services.market_quote_identity import blocked_ids
"""Advisory price checks against recent same-item, same-world observations."""
from datetime import timezone, timedelta
from statistics import median
from sqlalchemy import or_
from sqlmodel import select, func
from app.models import Character, MarketObservation, SharedMarketQuote, SystemMarketQuote
from app.services.online_auth import online_enabled

WINDOW_DAYS = 30
SAMPLE_LIMIT = 5
FACTOR = 3


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def review_quote(session, character, payload, item_key, original=None):
    observed = utc(payload.observed_at)
    own = Character.owner_id == character.owner_id if character.owner_id else Character.id == character.id
    visible = or_(own, MarketObservation.id.in_(select(SharedMarketQuote.observation_id).where(SharedMarketQuote.id.not_in(blocked_ids(session,'community'))))) if online_enabled() else own
    query = select(MarketObservation).join(Character, Character.id == MarketObservation.character_id).where(
        visible, MarketObservation.cleared == False, MarketObservation.item_name == item_key,
        func.lower(MarketObservation.world) == ' '.join(payload.world.split()).lower(),
        MarketObservation.observed_at <= observed,
        MarketObservation.observed_at >= observed - timedelta(days=WINDOW_DAYS))
    if original is not None:
        query = query.where(MarketObservation.id != original.id)
    rows = session.exec(query.order_by(MarketObservation.observed_at.desc(), MarketObservation.id.desc()).limit(50)).all()
    system_rows=_system_rows(session,payload,item_key)
    rows=sorted([*rows,*system_rows],key=lambda r:utc(r.observed_at),reverse=True)[:50]
    return _summarize(rows,payload,item_key,original)


def _system_rows(session,payload,item_key):
    from app.services.system_market_feed import query
    end=utc(payload.observed_at)
    return session.exec(query(item_key,payload.world,start=end-timedelta(days=WINDOW_DAYS),end=end,session=session).order_by(SystemMarketQuote.observed_at.desc(),SystemMarketQuote.id.desc()).limit(50)).all()


def review_system_quote(session,payload,item_key):
    end=utc(payload.observed_at)
    rows=session.exec(select(MarketObservation).join(SharedMarketQuote,SharedMarketQuote.observation_id==MarketObservation.id).where(
        SharedMarketQuote.id.not_in(blocked_ids(session,'community')),MarketObservation.cleared==False,MarketObservation.item_name==item_key,
        func.lower(MarketObservation.world)==payload.world.lower(),MarketObservation.observed_at<=end,
        MarketObservation.observed_at>=end-timedelta(days=WINDOW_DAYS)).order_by(MarketObservation.observed_at.desc(),MarketObservation.id.desc()).limit(50)).all()
    rows=sorted([*rows,*_system_rows(session,payload,item_key)],key=lambda r:utc(r.observed_at),reverse=True)[:50]
    return _summarize(rows,payload,item_key)


def _summarize(rows,payload,item_key,original=None):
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
                'latest_at': _public_sample_time(samples[0]),
                'latest_timestamp_precision':'10_minutes'if isinstance(samples[0],SystemMarketQuote)else'exact',
                'oldest_at': _public_sample_time(samples[-1])})
    return {'warnings': warnings, 'window_days': WINDOW_DAYS, 'sample_limit': SAMPLE_LIMIT,
            'factor': FACTOR, 'method': 'median_recent_same_item_world',
            'message': 'Confira os valores: a diferença pode ser real ou um erro de digitação.' if warnings else None}


def _public_sample_time(row):
    from app.services.market_time import approximate
    return (approximate(row.observed_at)if isinstance(row,SystemMarketQuote)else utc(row.observed_at)).isoformat()
