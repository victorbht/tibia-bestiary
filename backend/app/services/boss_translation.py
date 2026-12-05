"""Portuguese translations of public boss reference text, with safe original fallback.

Only public reference text is sent to the translation endpoint. Character data,
progress and credentials are never included. Successful translations are cached.
"""
from collections import Counter
from functools import lru_cache
import html
import json
import re
import hashlib
import time
from threading import BoundedSemaphore
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

REQUEST_SLOTS = BoundedSemaphore(3)
TRANSLATION_POLICY = "pt-BR-v2-chunked"
TEXT_FIELDS = ("location", "strategy", "notes", "spawn_type")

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


def translation_key(text, terms=()):
    return hashlib.sha256(json.dumps([TRANSLATION_POLICY,text,list(terms)],ensure_ascii=False).encode()).hexdigest()


def split_translation_text(text, limit=1200):
    """Preserve every separator; a chunk boundary never cuts a word or protected token."""
    chunks, current = [], ""
    for word in re.findall(r"\s+|\S+",text):
        if len(word.encode())>limit:
            # Extremely long whitespace can be safely retained without a request.
            if not word.isspace():
                raise TranslationUnavailable("Reference contains an oversized word")
            parts=[word[i:i+limit//4] for i in range(0,len(word),limit//4)]
        else:
            parts=[word]
        for part in parts:
            if current and len((current+part).encode())>limit:
                chunks.append(current);current=""
            current+=part
    if current:chunks.append(current)
    return chunks


def request_translation(masked, deadline):
    remaining=deadline-time.monotonic()
    if remaining<=0 or not REQUEST_SLOTS.acquire(timeout=max(0,remaining)):
        raise TranslationUnavailable("Translation deadline exceeded")
    try:
        request = Request(TRANSLATION_URL + "?" + urlencode({"client":"gtx","sl":"en","tl":"pt","dt":"t","q":masked}),
                          headers={"User-Agent":"TibiaTracker/1.0","Accept":"application/json"})
        for attempt in range(2):
            remaining=deadline-time.monotonic()
            if remaining<=0:raise TranslationUnavailable("Translation deadline exceeded")
            try:
                with urlopen(request,timeout=min(6,remaining)) as response:
                    payload=json.load(response)
                break
            except HTTPError as error:
                # Do not repeatedly hit a rate-limited provider.
                if attempt or error.code not in {502,503,504}:raise
            except OSError:
                if attempt:raise
        try:
            if not isinstance(payload,list) or not payload or not isinstance(payload[0],list):
                raise TranslationUnavailable("Invalid translation response")
            if any(not isinstance(segment,list) or not segment or segment[0] is not None and not isinstance(segment[0],str) for segment in payload[0]):
                raise TranslationUnavailable("Invalid translation segments")
            translated="".join(segment[0] for segment in payload[0] if segment[0])
        except (TypeError,IndexError,KeyError):
            raise TranslationUnavailable("Invalid translation response")
        if not isinstance(translated,str) or not translated.strip():
            raise TranslationUnavailable("Empty translation response")
        return translated
    finally:
        REQUEST_SLOTS.release()


@lru_cache(maxsize=2048)
def translate_reference(text, terms=()):
    if not text:return text
    if len(text)>50000:raise TranslationUnavailable("Reference text exceeds translation limit")
    protected={}
    masked=text
    present=[term for term in terms if term and term in text]
    if present:
        pattern=re.compile(r"(?<!\w)(?:"+"|".join(re.escape(term) for term in present)+r")(?!\w)")
        def protect(match):
            token=f"ZXQTERM{len(protected)}QXZ"
            protected[token]=match.group(0)
            return token
        masked=pattern.sub(protect,text)
    if protected and not re.search(r"[A-Za-z]",re.sub(r"ZXQTERM\d+QXZ","",masked)):
        return text
    deadline=time.monotonic()+16
    translated_parts=[]
    for part in split_translation_text(masked):
        core=part.strip()
        if not core:
            translated_parts.append(part);continue
        prefix=part[:len(part)-len(part.lstrip())]
        suffix=part[len(part.rstrip()):]
        translated_parts.append(prefix+request_translation(core,deadline)+suffix)
    translated=html.unescape("".join(translated_parts))
    for token,original in protected.items():
        # Harmless case/spacing changes are accepted; missing or repeated names are not.
        number=re.search(r"\d+",token).group()
        pattern=re.compile(r"ZXQ\s*TERM\s*"+number+r"\s*QXZ",re.IGNORECASE)
        translated,count=pattern.subn(lambda _:original,translated)
        if count!=1:raise TranslationUnavailable("Translation modified a protected game name")
    if re.search(r"ZXQ\s*TERM\s*\d+\s*QXZ",translated,re.IGNORECASE):
        raise TranslationUnavailable("Unrestored game name")
    if numbers(translated)!=numbers(text):
        raise TranslationUnavailable("Translation modified reference numbers")
    if translated.casefold().strip()==text.casefold().strip():
        raise TranslationUnavailable("Provider returned untranslated prose")
    return translated


def localize_boss_details(details, terms=(), cached=None):
    from concurrent.futures import ThreadPoolExecutor
    original = {key: details.get(key) for key in TEXT_FIELDS}
    result = {**details, "original_texts": original, "translated_fields": [], "untranslated_fields": [], "text_language": "pt-BR", "translation_provider": "Google Translate"}
    def translate_field(entry):
        key, value = entry
        if key == "spawn_type":
            parts=[part.strip() for part in value.split(",")]
            if all(part.casefold() in SPAWN_TYPES for part in parts):
                return key, ", ".join(SPAWN_TYPES[part.casefold()] for part in parts), True
        saved=(cached or {}).get(translation_key(value,terms))
        if saved and numbers(saved)==numbers(value):
            return key,saved,True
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
