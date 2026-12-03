"""Portuguese translations of public boss reference text, with safe original fallback.

Only public reference text is sent to the translation endpoint. Character data,
progress and credentials are never included. Successful translations are cached.
"""
from collections import Counter
from functools import lru_cache
import html
import json
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

TRANSLATION_URL = "https://translate.googleapis.com/translate_a/single"
SPAWN_TYPES = {
    "regular": "Regular", "normal": "Normal", "triggered": "Acionado por mecanismo ou evento",
    "raid": "Invasão", "raids": "Invasões", "random": "Aleatório", "unique": "Único",
    "event": "Evento", "summon": "Invocação", "summoned": "Invocado", "daily": "Diário",
    "spawn": "Aparição regular", "scripted": "Acionado por evento",
}


class TranslationUnavailable(ValueError):
    pass


def reference_terms(name, info):
    terms = {name}
    leading_words = {"Throw", "Use", "Kill", "Defeat", "Attack", "Visit", "Enter", "Leave", "Reach", "From", "Inside", "In", "At", "When", "After", "Before", "Then", "Simply", "Part", "Complete", "Completing", "To", "of", "the", "a", "an", "Lure", "Move", "Wait", "Repeat", "Rotate", "Destroy", "Fight", "Talk", "Bring", "Find", "Take", "Return", "Go", "Head", "Approach", "Keep", "Avoid"}
    generic_terms = {"Earth Damage", "Fire Damage", "Ice Damage", "Energy Damage", "Death Damage", "Holy Damage", "Physical Damage", "Life Drain", "Boss Room"}
    capitals = r"\b[A-Z][A-Za-z'’\-]*(?:\s+(?:[A-Z][A-Za-z'’\-]*|of|the|a|an))*\b"
    for key in ("location", "notes", "strategy"):
        value = info.get(key)
        if not isinstance(value, str):
            continue
        for target, label in re.findall(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", value):
            if target.startswith(("File:", "Image:", "Arquivo:", "Category:")):
                continue
            term = label or target.split("#")[0]
            if term:
                terms.add(term)
        for candidate in re.findall(capitals, value):
            words = candidate.split()
            while words and words[0] in leading_words:
                words.pop(0)
            while words and words[-1] in {"of", "the", "a", "an"}:
                words.pop()
            term = " ".join(words)
            if len([word for word in words if word[0].isupper()]) >= 2 and term not in generic_terms:
                terms.add(term)
        # SQM is a game tile, not a square metre. Preserve the original unit.
        terms.update(re.findall(r"\b\d+(?:-\d+)?\s*sqm\b", value, re.IGNORECASE))
        terms.update(re.findall(r"\bsqm\b", value, re.IGNORECASE))
    return tuple(sorted(terms, key=lambda item: (-len(item), item)))


def numbers(value):
    return Counter(re.sub(r"[.,]", "", number) for number in re.findall(r"\d+(?:[.,]\d+)*", value))


@lru_cache(maxsize=2048)
def translate_reference(text, terms=()):
    if not text:
        return text
    if len(text) > 16000:
        raise TranslationUnavailable("Reference text exceeds translation limit")
    protected = {}
    masked = text
    # One substitution pass prevents a term from modifying another placeholder.
    present = [term for term in terms if term and term in text]
    if present:
        pattern = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(term) for term in present) + r")(?!\w)")
        def protect(match):
            token = f"ZXQTERM{len(protected)}QXZ"
            protected[token] = match.group(0)
            return token
        masked = pattern.sub(protect, text)
    # Place names alone need no external translation.
    if protected and masked in protected:
        return text
    request = Request(TRANSLATION_URL + "?" + urlencode({"client": "gtx", "sl": "en", "tl": "pt", "dt": "t", "q": masked}),
                      headers={"User-Agent": "TibiaTracker/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=6) as response:
        payload = json.load(response)
    try:
        translated = "".join(segment[0] for segment in payload[0] if segment[0])
    except (TypeError, IndexError, KeyError):
        raise TranslationUnavailable("Invalid translation response")
    if not translated.strip():
        raise TranslationUnavailable("Empty translation response")
    for token, original in protected.items():
        if translated.count(token) != 1:
            raise TranslationUnavailable("Translation modified a protected game name")
        translated = translated.replace(token, original)
    translated = html.unescape(translated)
    if numbers(translated) != numbers(text):
        raise TranslationUnavailable("Translation modified reference numbers")
    return translated


def localize_boss_details(details, terms=()):
    from concurrent.futures import ThreadPoolExecutor
    original = {key: details.get(key) for key in ("location", "strategy", "notes", "spawn_type")}
    result = {**details, "original_texts": original, "translated_fields": [], "untranslated_fields": [], "text_language": "pt-BR", "translation_provider": "Google Translate"}
    def translate_field(entry):
        key, value = entry
        if key == "spawn_type" and value.casefold() in SPAWN_TYPES:
            return key, SPAWN_TYPES[value.casefold()], True
        try:
            return key, translate_reference(value, terms), True
        except (OSError, ValueError, TypeError):
            return key, value, False
    fields = [(key, value) for key, value in original.items() if value]
    if fields:
        with ThreadPoolExecutor(max_workers=3) as pool:
            for key, value, success in pool.map(translate_field, fields):
                result[key] = value
                result["translated_fields" if success else "untranslated_fields"].append(key)
    if result["untranslated_fields"]:
        result["text_language"] = "mixed" if result["translated_fields"] else "en"
    return result
