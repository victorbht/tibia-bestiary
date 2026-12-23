"""Reviewed event targets; ordinary creatures on event routes are excluded.
Sources:
https://www.tibiawiki.com.br/wiki/Lightbearer
https://www.tibiawiki.com.br/wiki/Invas%C3%B5es_de_Eventos
"""
LIGHTBEARER = frozenset(name.casefold() for name in (
    "Acolyte of Darkness", "Bane of Light", "Bride of Night", "Doomsday Cultist",
    "Duskbringer", "Herald of Gloom", "Midnight Spawn", "Midnight Warrior",
    "Nightslayer", "Shadow Hound",
))


def creature_events(name):
    if name.casefold() in LIGHTBEARER:
        return ["The Lightbearer"]
    return {"grynch clan goblin": ["Christmas"],
            "undead jester": ["April Month of Pranks"]}.get(name.casefold(), [])
