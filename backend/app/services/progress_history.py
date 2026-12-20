"""Transactional progress journal. Undo restores only unchanged, independent state."""
import json
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlmodel import Session, select

from app.database import begin_character_write
from app.models import BestiaryProgress, BestiaryUpdate, Boss, BosstiaryProgress, Creature, HuntImport, PawFurProgress, ProgressChange

MODELS = {
    "bestiary": (BestiaryProgress, "creature_id", ("kills", "echo_warden_completed", "animus_mastery")),
    "bosstiary": (BosstiaryProgress, "boss_id", ("kills",)),
    "paw_fur": (PawFurProgress, "task_slug", ("kills", "completed_runs", "boss_killed", "active")),
    "hunt": (HuntImport, "id", ("raw_text", "content_hash", "loot_items_json", "analyser_data_json", "progress_json", "spot_slug", "duration_seconds", "created_at")),
}


def _value(value):
    if isinstance(value, datetime):
        return value.replace(tzinfo=value.tzinfo or timezone.utc).astimezone(timezone.utc).isoformat()
    return value


def capture_state(session: Session, character_id: int, hunt_id: int | None = None, hunt_ids: list[int] | None = None) -> dict:
    session.flush()
    result = {}
    for kind, (model, key_field, fields) in MODELS.items():
        if kind == "hunt":
            ids = hunt_ids if hunt_ids is not None else ([hunt_id] if hunt_id is not None else [])
            rows = session.exec(select(HuntImport).where(HuntImport.character_id == character_id, HuntImport.id.in_(ids))).all() if ids else []
        else:
            rows = session.exec(select(model).where(model.character_id == character_id)).all()
        for row in rows:
            if row is None or row.character_id != character_id:
                continue
            key = getattr(row, key_field)
            result[f"{kind}:{key}"] = {"kind": kind, "key": key,
                "state": {field: _value(getattr(row, field)) for field in fields}}
    return result


def _label(session, kind, key):
    if kind in ("bestiary", "bosstiary"):
        target = session.get(Creature if kind == "bestiary" else Boss, key)
        return target.name if target else f"Registro #{key}"
    return f"Hunt #{key}" if kind == "hunt" else str(key).replace("-", " ").title()


def record_change(session: Session, character_id: int, before: dict, kind: str, title: str,
                  hunt_id: int | None = None, reversible: bool = True) -> ProgressChange | None:
    after = capture_state(session, character_id, hunt_id)
    changes = []
    for identity in sorted(before.keys() | after.keys()):
        previous, current = before.get(identity), after.get(identity)
        if previous == current:
            continue
        entry = current or previous
        changes.append({"identity": identity, "kind": entry["kind"], "key": entry["key"],
            "name": _label(session, entry["kind"], entry["key"]),
            "before": previous["state"] if previous else None, "after": current["state"] if current else None})
    if not changes:
        return None
    event = ProgressChange(character_id=character_id, kind=kind, title=title,
        changes_json=json.dumps(changes, ensure_ascii=False), reversible=reversible)
    session.add(event)
    session.flush()
    return event


def _dependencies(changes):
    keys = {row["identity"] for row in changes}
    if any(row["kind"] == "hunt" for row in changes):
        keys.add("hunt_timeline")
    return keys


def undo_block_reason(session: Session, event: ProgressChange, current: dict | None = None, later_events: list | None = None) -> str | None:
    if event.undone_at:
        return "Esta alteração já foi desfeita."
    if not event.reversible or event.undo_of is not None:
        return "Registro informativo; não pode ser desfeito."
    changes = json.loads(event.changes_json)
    keys = _dependencies(changes)
    later = later_events if later_events is not None else session.exec(select(ProgressChange).where(
        ProgressChange.character_id == event.character_id, ProgressChange.id > event.id,
        ProgressChange.undone_at == None, ProgressChange.undo_of == None,
    ).order_by(ProgressChange.id.desc())).all()
    for other in later:
        if other.id <= event.id:
            continue
        if keys & _dependencies(json.loads(other.changes_json)):
            if other.kind in ('hunt_transfer_in','hunt_transfer_out'):
                return 'Uma transferência posterior alterou estes dados. Para trocar o personagem novamente, use Transferir no histórico da hunt.'
            return f"Desfaça primeiro a alteração #{other.id}: {other.title}."
    hunt_id = next((row["key"] for row in changes if row["kind"] == "hunt"), None)
    state = current if current is not None else capture_state(session, event.character_id, hunt_id)
    for row in changes:
        actual = state.get(row["identity"])
        expected = row["after"]
        if row["kind"] == "hunt" and isinstance(expected, dict):
            # Older journal entries predate these optional metadata columns.
            # Only migration defaults are compatible; new associations still block undo.
            expected = {"analyser_data_json": "", "progress_json":"{}", "spot_slug": None, **expected}
        if row["kind"] == "bestiary" and isinstance(expected, dict):
            expected = {"animus_mastery": False, **expected}
        if (actual["state"] if actual else None) != expected:
            return "Os dados foram alterados depois deste registro. A reversão foi bloqueada para preservar o progresso atual."
    return None


def event_payload(session: Session, event: ProgressChange, details: bool = False, current: dict | None = None, later_events: list | None = None) -> dict:
    changes = json.loads(event.changes_json)
    reason = undo_block_reason(session, event, current, later_events)
    result = {"id": event.id, "kind": event.kind, "title": event.title, "created_at": _value(event.created_at),
        "undone_at": _value(event.undone_at), "undo_of": event.undo_of, "can_undo": reason is None,
        "blocked_reason": reason, "affected_count": len([row for row in changes if row["kind"] != "hunt"])}
    for kind, label in (("bestiary", "bestiary_delta"), ("bosstiary", "boss_delta")):
        result[label] = sum((row["after"] or {}).get("kills", 0) - (row["before"] or {}).get("kills", 0)
            for row in changes if row["kind"] == kind)
    if details:
        # Raw hunts remain in the protected hunt detail endpoint, never in the journal response.
        result["changes"] = [{"name": row["name"], "kind": row["kind"],
            "before": {"present": row["before"] is not None} if row["kind"] == "hunt" else row["before"],
            "after": {"present": row["after"] is not None} if row["kind"] == "hunt" else row["after"]}
            for row in changes]
    return result


def undo_change(session: Session, character_id: int, event_id: int) -> dict:
    begin_character_write(session)
    event = session.get(ProgressChange, event_id)
    if event is None or event.character_id != character_id:
        raise HTTPException(404, "Alteração não encontrada.")
    reason = undo_block_reason(session, event)
    if reason:
        raise HTTPException(409, reason)
    changes = json.loads(event.changes_json)
    inverse = []
    for entry in changes:
        model, key_field, _ = MODELS[entry["kind"]]
        row = session.exec(select(model).where(model.character_id == character_id,
            getattr(model, key_field) == entry["key"])).first()
        previous = entry["before"]
        if entry["kind"] == "bestiary":
            old_kills = (entry["after"] or {}).get("kills", 0)
            new_kills = (previous or {}).get("kills", 0)
            session.add(BestiaryUpdate(character_id=character_id, creature_id=entry["key"],
                previous_kills=old_kills, new_kills=new_kills, difference=new_kills-old_kills, source="history_undo"))
        if previous is None:
            if row is not None:
                session.delete(row)
        else:
            values = {**previous}
            if entry["kind"] == "hunt":
                values["created_at"] = datetime.fromisoformat(values["created_at"])
            if row is None:
                row = model(character_id=character_id, **{key_field: entry["key"]}, **values)
            else:
                for field, value in values.items():
                    setattr(row, field, value)
                if hasattr(row, "updated_at"):
                    row.updated_at = datetime.now(timezone.utc)
            session.add(row)
        inverse.append({**entry, "before": entry["after"], "after": entry["before"]})
    event.undone_at = datetime.now(timezone.utc)
    session.add(event)
    reversal = ProgressChange(character_id=character_id, kind="undo", title=f"Reversão de #{event.id}: {event.title}",
        changes_json=json.dumps(inverse, ensure_ascii=False), reversible=False, undo_of=event.id)
    session.add(reversal)
    session.commit()
    return {"undone_id": event.id, "message": "Alteração desfeita. O histórico foi preservado."}
