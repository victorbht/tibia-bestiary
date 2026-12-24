"""Versions depend exclusively on already-public quote fields, never capture evidence."""
import hashlib,json
from datetime import datetime,timezone
from sqlmodel import select
from app.models import MarketQuoteModeration,MarketObservation,SharedMarketQuote,SystemMarketQuote,SystemMarketAvailability


def version(row):
    stamp=row['observed_at'];stamp=datetime.fromisoformat(stamp.replace('Z','+00:00'))if isinstance(stamp,str)else stamp
    stamp=stamp.replace(tzinfo=stamp.tzinfo or timezone.utc).astimezone(timezone.utc).isoformat()
    fields=[row['id'],row['item_name'],(row.get('world')or'').casefold(),row.get('buy_offer'),row.get('sell_offer'),stamp,row.get('availability_state')]
    return hashlib.sha256(json.dumps(fields,separators=(',',':')).encode()).hexdigest()


def tagged(row):return {**row,'version':version(row)}


def identity(public_id):
    if public_id>0:return 'community',public_id
    if public_id< -1_000_000_000_000:return 'availability',-public_id-1_000_000_000_000
    if public_id<0 and public_id> -1_000_000_000_000:return 'system',-public_id
    return None,None


def raw_quotes(session,public_ids,kind):
    ids={identity(value)[1]for value in public_ids if identity(value)[0]==kind}
    if not ids:return {}
    if kind=='community':
        from app.services.community_market import quote
        rows=session.exec(select(MarketObservation,SharedMarketQuote).join(SharedMarketQuote,SharedMarketQuote.observation_id==MarketObservation.id).where(SharedMarketQuote.id.in_(ids),MarketObservation.cleared==False)).all()
        return {shared.id:quote(row,shared)for row,shared in rows}
    if kind=='system':
        from app.services.system_market_feed import quote
        return {-r.id:quote(r)for r in session.exec(select(SystemMarketQuote).where(SystemMarketQuote.id.in_(ids),SystemMarketQuote.cleared==False)).all()}
    from app.services.market_availability import public
    return {-(1_000_000_000_000+r.id):public(r)for r in session.exec(select(SystemMarketAvailability).where(SystemMarketAvailability.id.in_(ids),SystemMarketAvailability.cleared==False)).all()}


def policies(session):
    key='market_quote_policies'
    if key not in session.info:
        result={}
        for row in session.exec(select(MarketQuoteModeration).order_by(MarketQuoteModeration.id.desc())).all():
            result.setdefault((row.quote_id,row.quote_version),row.decision)
        session.info[key]=result
    return session.info[key]


def blocked_ids(session,kind):
    cache=session.info.setdefault('market_quote_blocks',{})
    if kind not in cache:
        rules=policies(session);ids={public_id for public_id,ver in rules if identity(public_id)[0]==kind and rules[(public_id,ver)]=='exclude'}
        quotes=raw_quotes(session,ids,kind)
        cache[kind]={identity(public_id)[1]for public_id,row in quotes.items()if rules.get((public_id,row['version']))=='exclude'}
    return cache[kind]


def invalidate(session):
    session.info.pop('market_quote_blocks',None);session.info.pop('market_quote_policies',None)
