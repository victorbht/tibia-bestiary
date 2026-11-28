from datetime import datetime, timezone
from sqlmodel import Session, select
from app.models import Character, ItemMarketPrice
from app.database import begin_character_write
from app.services.item_market import canonical_item_name


def character_market_prices(session: Session, character_id: int, names: list[str]) -> dict[str, dict]:
    keys = {canonical_item_name(name) for name in names}
    if not keys:
        return {}
    rows = session.exec(select(ItemMarketPrice).where(ItemMarketPrice.character_id == character_id,
        ItemMarketPrice.item_name.in_(keys))).all()
    return {row.item_name: {"unit_market_value": row.unit_price, "market_value_updated_at": row.updated_at} for row in rows}


def save_market_price(session: Session, character_id: int, name: str, price: int | None) -> dict | None:
    begin_character_write(session)
    if not session.get(Character, character_id):
        return None
    key = canonical_item_name(name)
    if not key:
        return {"error": "invalid_name"}
    row = session.exec(select(ItemMarketPrice).where(ItemMarketPrice.character_id == character_id,
        ItemMarketPrice.item_name == key)).first()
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
