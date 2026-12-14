"""Closed, shared allowlist for capture recognition and collector ingestion."""
from functools import lru_cache
from app.services.delivery_tasks import DELIVERY_TASKS
from app.services.item_relevance import _IMBUEMENT_GROUPS,_canonical_name

CATALOG_VERSION=3
ANCHORS=('Tibia Coin','Gold Token','Silver Token')
SCROLLS=tuple(f'{tier} {name} Scroll'for tier in ('Basic','Powerful')for name in ('Void','Vampirism','Strike'))
SCROLL_SOURCE='https://tibia.gg/en/wiki/imbuement-scrolls'


def item_key(value):return _canonical_name(' '.join(value.replace('’',"'").split()))


@lru_cache(maxsize=1)
def capture_items():
    rows={item_key(name):name for name in ANCHORS}
    for name in DELIVERY_TASKS:rows.setdefault(item_key(name),name)
    for names in _IMBUEMENT_GROUPS.values():
        for name in names:rows.setdefault(item_key(name),name)
    for name in SCROLLS:rows[item_key(name)]=name
    rows['tibia coins']='Tibia Coin'
    return rows


def resolve_item(value):
    return capture_items().get(item_key(value)) if isinstance(value,str) else None
