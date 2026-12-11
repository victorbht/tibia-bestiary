from datetime import datetime, timezone
from sqlmodel import Session, select
from app.models import Character, ItemMarketPrice, MarketObservation
from app.database import begin_character_write
from app.services.item_market import canonical_item_name


def character_market_prices(session: Session, character_id: int, names: list[str]) -> dict[str, dict]:
    keys = {canonical_item_name(name) for name in names}
    if not keys:
        return {}
    rows = session.exec(select(ItemMarketPrice).where(ItemMarketPrice.character_id == character_id,
        ItemMarketPrice.item_name.in_(keys))).all()
    character=session.get(Character,character_id)
    world=(character.world or '').strip().casefold()if character else ''
    # Unattributed legacy references remain available only when no world is set.
    result={row.item_name:{"unit_market_value":row.unit_price,"market_value_updated_at":row.updated_at,"market_value_world":None}for row in rows}if not world else {}
    observations=session.exec(select(MarketObservation).where(MarketObservation.character_id==character_id,MarketObservation.item_name.in_(keys)).order_by(MarketObservation.observed_at.desc(),MarketObservation.id.desc())).all()
    seen=set()
    for row in observations:
        if (row.world or '').strip().casefold()!=world or row.item_name in seen:continue
        seen.add(row.item_name)
        value=None if row.cleared else row.reference_price if row.reference_price is not None else row.buy_offer
        result[row.item_name]={"unit_market_value":value,"market_value_updated_at":row.observed_at,"market_value_world":row.world}
    return result


def save_market_price(session: Session, character_id: int, name: str, price: int | None) -> dict | None:
    begin_character_write(session)
    if not session.get(Character, character_id):
        return None
    key = canonical_item_name(name)
    if not key:
        return {"error": "invalid_name"}
    row = session.exec(select(ItemMarketPrice).where(ItemMarketPrice.character_id == character_id,
        ItemMarketPrice.item_name == key)).first()
    character=session.get(Character,character_id)
    session.add(MarketObservation(character_id=character_id,item_name=key,display_name=name.strip(),world=(character.world or '').strip()or None,reference_price=price,cleared=price is None,source='legacy_editor'))
    if price is None:
        if row:
            session.delete(row)
        session.commit()
        return {"item_name": key, "unit_market_value": None, "market_value_updated_at": None}
    if row is None:
        row = ItemMarketPrice(character_id=character_id, item_name=key, unit_price=price)
    row.unit_price = price
    row.updated_at = datetime.now(timezone.utc)
    session.add(row)
    session.commit()
    session.refresh(row)
    return {"item_name": key, "unit_market_value": row.unit_price, "market_value_updated_at": row.updated_at}


def equipment_purchase_prices(session,character):
    """Purchase estimates use asks, not bids. Legacy explicit-world equipment values stay labelled."""
    world=(character.world or '').strip().casefold()
    if not world:return []
    prices={canonical_item_name(p['name']):p for p in (character.equipment or {}).get('prices',[])if p['world'].strip().casefold()==world}
    rows=session.exec(select(MarketObservation).where(MarketObservation.character_id==character.id).order_by(MarketObservation.observed_at.desc(),MarketObservation.id.desc())).all()
    seen=set()
    for row in rows:
        if (row.world or '').strip().casefold()!=world or row.item_name in seen:continue
        seen.add(row.item_name)
        value=None if row.cleared else row.sell_offer if row.sell_offer is not None else row.reference_price
        if value is None:prices.pop(row.item_name,None)
        else:prices[row.item_name]={'name':row.item_name,'world':row.world,'unit_price':value,'updated_at':(row.observed_at.replace(tzinfo=timezone.utc)if row.observed_at.tzinfo is None else row.observed_at).isoformat(),'source':'market_observation'}
    return list(prices.values())
