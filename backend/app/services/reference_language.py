"""Pure metadata for stored Portuguese references and legacy translation keys."""
from collections import Counter
import hashlib
import json
import re

TRANSLATION_POLICY = "pt-BR-v2-chunked"
TEXT_FIELDS = ("location", "strategy", "notes", "spawn_type")

SPAWN_TYPES = {
    "regular": "Regular", "normal": "Normal", "triggered": "Acionado por mecanismo ou evento",
    "raid": "Invasão", "raids": "Invasões", "random": "Aleatório", "unique": "Único",
    "event": "Evento", "summon": "Invocação", "summoned": "Invocado", "daily": "Diário",
    "spawn": "Aparição regular", "scripted": "Acionado por evento",
}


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


