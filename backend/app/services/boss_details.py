"""Published boss descriptions and read-only creature combat references; never changes progress."""
from app.services.equipment_attacks import attack_elements
from functools import lru_cache
import html
import json
import math
import re
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

BASE = "https://tibiadata.bytewizards.de/api/v1/creatures/"


def plain_wiki(value):
    if not isinstance(value, str) or value.strip() in ("", "?", "--"):
        return None
    value = re.sub(r"<gallery\b[^>]*>.*?</gallery>", "", value, flags=re.IGNORECASE | re.DOTALL)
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
    value = re.sub(r"(?im)^\s*[^\n|]+\.(?:jpg|jpeg|png|gif)(?:\|[^\n]*)?\s*$", "", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    value = re.sub(r"\(\s*\)", "", value)
    value = re.sub(r"[ \t]+([.,;:!?])", r"\1", value)
    return html.unescape(value).strip() or None


ELEMENT_MODIFIERS = {"physicalPercent": "physicalDamageModifier", "earthPercent": "earthDamageModifier", "firePercent": "fireDamageModifier", "deathPercent": "deathDamageModifier", "energyPercent": "energyDamageModifier", "holyPercent": "holyDamageModifier", "icePercent": "iceDamageModifier"}


def normalize_resistances(structured):
    summary = structured.get("resistanceSummary") or {}
    info = structured.get("infobox") or {}
    if not isinstance(summary, dict) or not isinstance(info, dict):
        raise ValueError("Invalid resistance reference")
    values, uncertain = {}, []
    for key, raw_key in ELEMENT_MODIFIERS.items():
        value = summary.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            continue
        values[key] = value
        if "?" in str(info.get(raw_key) or ""):
            uncertain.append(key)
    return values, uncertain


def normalize_details(payload, name):
    if not isinstance(payload, dict) or str(payload.get("name", "")).casefold() != name.casefold():
        raise ValueError("Boss reference does not match requested boss")
    structured = payload.get("structuredData") or {}
    if not isinstance(structured, dict):
        raise ValueError("Invalid creature reference")
    info = structured.get("infobox") or {}
    resistances, uncertain = normalize_resistances(structured)
    return {
        "name": name,
        "attack_elements": attack_elements(info.get("maxDamage")),
        "hitpoints": payload.get("hitpoints"), "experience": payload.get("experience"),
        "location": plain_wiki(info.get("location")),
        "strategy": plain_wiki(info.get("strategy")),
        "notes": plain_wiki(info.get("notes")),
        "spawn_type": plain_wiki(info.get("spawnType")),
        "resistances": resistances,
        "resistance_uncertain": uncertain,
        "source": "TibiaData / TibiaWiki", "source_url": "https://tibia.fandom.com/wiki/" + quote(name.replace(" ", "_"), safe=""),
        "updated_at": payload.get("lastUpdated"),
    }


@lru_cache(maxsize=512)
def _cached_details(name, hour):
    request = Request(BASE + quote(name, safe=""), headers={"User-Agent": "TibiaTracker/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=12) as response:
        payload = json.load(response)
    from app.services.reference_language import reference_terms
    details = normalize_details(payload, name)
    info = (payload.get("structuredData") or {}).get("infobox") or {}
    return details, reference_terms(name, info)


def get_boss_reference(name):
    from app.services.stored_boss_references import stored_reference
    from app.services.reference_language import TEXT_FIELDS
    saved=stored_reference(name)
    details=saved['reference'] if saved else _cached_details(name,int(time.time()//3600))[0]
    return {**details,'original_texts':{key:details.get(key) for key in TEXT_FIELDS},
            'translated_fields':[],'untranslated_fields':[],'text_language':'en'}


def get_boss_details(name, session=None):
    from app.services.boss_levels import boss_level_metadata
    from app.services.stored_boss_references import stored_reference, localize_stored
    from app.services.boss_debates import get_boss_debate
    from app.services.boss_combat_guides import combat_guide
    saved=stored_reference(name)
    if saved:
        result=localize_stored(saved)
        debate=get_boss_debate(name)
        if debate:result['debate']=debate
        return {**result, **boss_level_metadata(name),'combat_guide':combat_guide(name,result)}
    details, terms = _cached_details(name, int(time.time() // 3600))
    from app.services.translation_cache import cached_translations
    cached=cached_translations(session,details,terms)if session is not None else{}
    result=localize_stored({'reference':details,'terms':terms,'portuguese':{}},cached=cached)
    return {**result, **boss_level_metadata(name),'combat_guide':combat_guide(name,result)}


def get_creature_combat(name):
    from app.services.rattica_reference import DATA
    if name.casefold() in DATA['combat']:return DATA['combat'][name.casefold()]
    # Reuse the public source cache; combat data does not need text translation.
    details, _ = _cached_details(name, int(time.time() // 3600))
    return {key: details[key] for key in ("name", "resistances", "resistance_uncertain", "source", "source_url", "updated_at")}
