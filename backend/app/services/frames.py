"""Cosmetic frames belong to the account; species are deduplicated across characters."""
from app.services.achievements import build_achievements
from app.models import AccountAppearance, Character
from sqlmodel import select

FRAMES = (
    ("classic", "Aventureiro", None, 0, "Disponível desde o início"),
    ("bestiary", "Rastreador", "completed", 10, "Complete 10 criaturas"),
    ("echo", "Ecos", "echo", 5, "Conclua 5 Echo Wardens"),
    ("boss", "Conquistador", "bosses", 5, "Complete 5 bosses no Bosstiary"),
    ("quest", "Explorador", "quests", 5, "Confirme 5 quests concluídas"),
    ("animus", "Almas", "animus", 10, "Conclua 10 Animus Mastery"),
)

def appearance(session, owner):
    saved = session.get(AccountAppearance, owner)
    if saved is not None:
        return saved
    # Preserve a previous frame deterministically, without broadening badge sharing.
    old = session.exec(select(Character).where(Character.owner_id == owner, Character.frame_id.is_not(None))
                       .order_by(Character.is_main.desc(), Character.id)).first()
    return AccountAppearance(owner_id=owner, frame_id=old.frame_id if old else None)


def frame_catalog(session, owner):
    record = appearance(session, owner)
    metrics = build_achievements(session, owner)["metrics"]
    items = [{"id": key, "name": name, "requirement": label, "target": target,
              "current": metrics.get(metric, 0) if metric else 0,
              "unlocked": not metric or metrics.get(metric, 0) >= target}
             for key, name, metric, target, label in FRAMES]
    selected = next((item["id"] for item in items if item["id"] == record.frame_id and item["unlocked"]), None)
    return {"items": items, "selected": selected, "badges_public": record.badges_public, "scope": "account"}


def visible_frame(session, character):
    if not character.owner_id:
        return None
    record = appearance(session, character.owner_id)
    return frame_catalog(session, character.owner_id)["selected"] if record.frame_id else None
