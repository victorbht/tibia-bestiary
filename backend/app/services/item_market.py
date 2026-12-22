import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from sqlmodel import Session, select

from app.models import ItemNpcValue
from app.services.item_relevance import item_relevance

ITEM_DATA_API_URL = "https://tibiadata.bytewizards.de/api/v1/items"


def canonical_item_name(value: str) -> str:
    normalized = " ".join(value.casefold().strip().split())
    return re.sub(r"^(?:a|an)\s+", "", normalized)


def item_npc_values(session: Session, item_names: list[str]) -> dict[str, dict]:
    keys = {canonical_item_name(name) for name in item_names}
    if not keys:
        return {}
    rows = session.exec(select(ItemNpcValue).where(ItemNpcValue.item_name.in_(keys))).all()
    result = {
        row.item_name: {
            "unit_npc_value": row.npc_value or None,
            "npc_buyers": json.loads(row.buyers_json),
            "npc_sale_only": row.npc_sale_only and not bool(item_relevance(row.item_name)),
            "npc_source_url": row.source_url,
            "npc_value_updated_at": row.updated_at,
        }
        for row in rows
    }
    from app.services.rattica_reference import ITEMS
    for key in keys:
        reference=ITEMS.get(key,{})
        npc=reference.get('npc_reference')
        if npc and (key not in result or result[key]['unit_npc_value']is None):result[key]={'unit_npc_value':npc['npc_value'],'npc_buyers':npc['buyers'],
                            'npc_sale_only':False,'npc_source_url':reference['source_url'],
                            'npc_value_updated_at':datetime.fromisoformat(reference['checked_at'])}
    return result


def sync_item_npc_values(session: Session, item_names: list[str]) -> dict:
    unique = {canonical_item_name(name): name for name in item_names}
    existing = {
        row.item_name: row
        for row in session.exec(select(ItemNpcValue).where(ItemNpcValue.item_name.in_(set(unique)))).all()
    }
    created = 0
    updated = 0
    failed: list[str] = []

    with ThreadPoolExecutor(max_workers=12) as executor:
        futures = {executor.submit(_fetch_item_npc_value, key): key for key in unique}
        for future in as_completed(futures):
            key = futures[future]
            try:
                payload = future.result()
            except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, ValueError):
                failed.append(unique[key])
                continue

            row = existing.get(key)
            if row is None:
                row = ItemNpcValue(item_name=key, display_name=payload["display_name"])
                session.add(row)
                created += 1
            else:
                updated += 1
            row.display_name = payload["display_name"]
            row.npc_value = payload["npc_value"]
            row.buyers_json = json.dumps(payload["buyers"], ensure_ascii=False)
            row.primary_type = payload["primary_type"]
            row.notes = payload["notes"]
            row.npc_sale_only = payload["npc_sale_only"]
            row.source_url = payload["source_url"]
            row.updated_at = datetime.now(timezone.utc)

    session.commit()
    return {"created": created, "updated": updated, "failed": sorted(failed), "total": len(unique)}


def _fetch_item_npc_value(item_name: str) -> dict:
    from app.services.rattica_reference import ITEMS
    reference=ITEMS.get(canonical_item_name(item_name),{})
    npc=reference.get('npc_reference')
    if npc:return {'display_name':reference['name'],'npc_value':npc['npc_value'],'buyers':npc['buyers'],
                   'primary_type':reference['category'],'notes':reference['details']['notes'],
                   'npc_sale_only':False,'source_url':reference['source_url']}
    request = Request(
        f"{ITEM_DATA_API_URL}/{quote(item_name, safe='')}",
        headers={"User-Agent": "TibiaBestiaryTracker/1.0", "Accept": "application/json"},
    )
    with urlopen(request, timeout=15) as response:
        data = json.load(response)

    npc_value = _parse_price(data.get("npcValue"))
    attributes = data.get("additionalAttributes", {}).get("entries", [])
    sell_to = next((entry.get("value") for entry in attributes if entry.get("key") == "sellTo"), None)
    notes = str(next((entry.get("value") for entry in attributes if entry.get("key") == "notes"), "") or "")
    primary_type = str(data.get("primaryType") or "")
    is_currency = data.get("secondaryType") == "Currency"
    buyers = ["Moedas"] if is_currency and npc_value > 0 else _best_buyers(str(sell_to or ""), npc_value)
    if not buyers:
        npc_value = 0
    return {
        "display_name": str(data.get("name") or item_name),
        "npc_value": npc_value,
        "buyers": buyers,
        "primary_type": primary_type or None,
        "notes": notes or None,
        "npc_sale_only": _is_npc_sale_only(item_name, primary_type, notes, buyers),
        "source_url": data.get("wikiUrl"),
    }


def _is_npc_sale_only(item_name: str, primary_type: str, notes: str, buyers: list[str]) -> bool:
    if not buyers or primary_type.casefold() != "creature products" or item_relevance(item_name):
        return False
    other_use_terms = re.compile(
        r"\b(?:quest|imbuement|outfit|addon|achievement|needed|required|used|use it|exchange|trade[ds]?|"
        r"mount|mission|access|ritual|forge|decorat(?:ion|ive)|tame|task)\b",
        re.IGNORECASE,
    )
    return not other_use_terms.search(notes)


def _parse_price(value: object) -> int:
    match = re.search(r"\d[\d,]*", str(value or ""))
    return int(match.group(0).replace(",", "")) if match else 0


def _best_buyers(sell_to: str, npc_value: int) -> list[str]:
    if npc_value <= 0 or not sell_to.strip() or sell_to.strip() == "--":
        return []
    candidates: list[tuple[str, int]] = []
    for raw in sell_to.split(","):
        part = raw.strip()
        if not part:
            continue
        name, separator, price_text = part.partition(":")
        name = name.split(";", 1)[0].strip()
        price = _parse_price(price_text) if separator else npc_value
        candidates.append((name, price or npc_value))
    best_price = max((price for _, price in candidates), default=0)
    return sorted({name for name, price in candidates if price == best_price and best_price == npc_value})
