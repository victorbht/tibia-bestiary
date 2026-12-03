"""Read-only boss reference data, cached for one hour; never changes progress."""
from functools import lru_cache
import html
import json
import re
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

BASE = "https://tibiadata.bytewizards.de/api/v1/creatures/"


def plain_wiki(value):
    if not isinstance(value, str) or value.strip() in ("", "?", "--"):
        return None
    value = re.sub(r"\[\[(?:File|Image|Arquivo|Category):[^\]]*\]\]", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", value)
    value = re.sub(r"\[\[([^\]]+)\]\]", r"\1", value)
    # Remove template syntax rather than displaying misleading template arguments.
    while re.search(r"\{\{[^{}]*\}\}", value):
        value = re.sub(r"\{\{[^{}]*\}\}", "", value)
    value = re.sub(r"<[^>]+>", "", value).replace("'''", "").replace("''", "")
    value = re.sub(r"(?im)^\s*(?:File|Image|Arquivo):[^\n]*(?:\n|$)", "", value)
    step = 0
    def number_step(match):
        nonlocal step
        step += 1
        return f"{step}. "
    value = re.sub(r"(?m)^#\s*", number_step, value)
    value = re.sub(r"\(\s*\)", "", value)
    value = re.sub(r"[ \t]+([.,;:!?])", r"\1", value)
    return html.unescape(value).strip() or None


def normalize_details(payload, name):
    if not isinstance(payload, dict) or str(payload.get("name", "")).casefold() != name.casefold():
        raise ValueError("Boss reference does not match requested boss")
    structured = payload.get("structuredData") or {}
    info = structured.get("infobox") or {}
    return {
        "name": name,
        "hitpoints": payload.get("hitpoints"), "experience": payload.get("experience"),
        "location": plain_wiki(info.get("location")),
        "strategy": plain_wiki(info.get("strategy")),
        "notes": plain_wiki(info.get("notes")),
        "spawn_type": plain_wiki(info.get("spawnType")),
        "resistances": {key: value for key, value in (structured.get("resistanceSummary") or {}).items()
                        if key in ("physicalPercent", "earthPercent", "firePercent", "deathPercent", "energyPercent", "holyPercent", "icePercent") and isinstance(value, (int, float))},
        "source": "TibiaData / TibiaWiki", "source_url": "https://tibia.fandom.com/wiki/" + quote(name.replace(" ", "_"), safe=""),
        "updated_at": payload.get("lastUpdated"),
    }


@lru_cache(maxsize=512)
def _cached_details(name, hour):
    request = Request(BASE + quote(name, safe=""), headers={"User-Agent": "TibiaTracker/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=12) as response:
        payload = json.load(response)
    from app.services.boss_translation import reference_terms
    details = normalize_details(payload, name)
    info = (payload.get("structuredData") or {}).get("infobox") or {}
    return details, reference_terms(name, info)


def get_boss_details(name):
    from app.services.boss_translation import localize_boss_details
    details, terms = _cached_details(name, int(time.time() // 3600))
    return localize_boss_details(details, terms)
