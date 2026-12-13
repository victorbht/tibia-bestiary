"""Cosmetic frames derived only from the selected character's current achievements."""
from app.services.achievements import build_achievements

FRAMES = (
    ("classic", "Aventureiro", None, 0, "Disponível desde o início"),
    ("bestiary", "Rastreador", "completed", 10, "Complete 10 criaturas"),
    ("echo", "Ecos", "echo", 5, "Conclua 5 Echo Wardens"),
    ("boss", "Conquistador", "bosses", 5, "Complete 5 bosses no Bosstiary"),
    ("quest", "Explorador", "quests", 5, "Confirme 5 quests concluídas"),
    ("animus", "Almas", "animus", 10, "Conclua 10 Animus Mastery"),
)

def frame_catalog(session, character):
    metrics = build_achievements(session, character.owner_id, character.id)["metrics"]
    items = [{"id": key, "name": name, "requirement": label, "target": target,
              "current": metrics.get(metric, 0) if metric else 0,
              "unlocked": not metric or metrics.get(metric, 0) >= target}
             for key, name, metric, target, label in FRAMES]
    selected = next((item["id"] for item in items if item["id"] == character.frame_id and item["unlocked"]), None)
    return {"items": items, "selected": selected}

def visible_frame(session, character):
    return frame_catalog(session, character)["selected"] if character.frame_id else None
