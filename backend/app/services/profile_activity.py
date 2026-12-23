"""Public milestones derived from the journal, without hunt payloads or exact times."""
import json
from sqlmodel import select
from app.models import ProgressChange, Creature, Boss, BestiaryProgress, BosstiaryProgress


def recent_activity(session, character_id, limit=20):
    creatures = {c.id: c for c in session.exec(select(Creature)).all()}
    bosses = {b.id: b for b in session.exec(select(Boss)).all()}
    best = {p.creature_id: p for p in session.exec(select(BestiaryProgress).where(BestiaryProgress.character_id == character_id)).all()}
    boss_progress = {p.boss_id: p for p in session.exec(select(BosstiaryProgress).where(BosstiaryProgress.character_id == character_id)).all()}
    changes = session.exec(select(ProgressChange).where(
        ProgressChange.character_id == character_id, ProgressChange.undone_at.is_(None),
        ProgressChange.undo_of.is_(None)).order_by(ProgressChange.created_at.desc(), ProgressChange.id.desc()).limit(200)).all()
    result, seen = [], set()
    for change in changes:
        try:
            entries = json.loads(change.changes_json)
        except (ValueError, TypeError):
            continue
        if not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, dict) or type(entry.get('key')) is not int:
                continue
            key, kind = entry['key'], entry.get('kind')
            before, after = entry.get('before') or {}, entry.get('after')
            if not isinstance(before, dict) or not isinstance(after, dict):
                continue
            target = creatures.get(key) if kind == 'bestiary' else bosses.get(key) if kind == 'bosstiary' else None
            current = best.get(key) if kind == 'bestiary' else boss_progress.get(key)
            if target is None or current is None:
                continue
            milestones = []
            old, new = before.get('kills', 0), after.get('kills', 0)
            if type(old) is not int or type(new) is not int:
                continue
            if kind == 'bestiary':
                if target.kills_required > 0 and old < target.kills_required <= min(new, current.kills):
                    milestones.append(('bestiary', None))
                for field, label in [('echo_warden_completed', 'echo'), ('animus_mastery', 'animus')]:
                    if before.get(field, False) is False and after.get(field) is True and getattr(current, field):
                        milestones.append((label, None))
            else:
                stages = [target.stage_1_kills, target.stage_2_kills, target.stage_3_kills]
                reached = [i for i, threshold in enumerate(stages, 1) if threshold > 0 and old < threshold <= min(new, current.kills)]
                if reached:
                    milestones.append(('bosstiary', max(reached)))
            for milestone, stage in milestones:
                identity = (milestone, key, stage)
                if identity in seen:
                    continue
                seen.add(identity)
                result.append({'kind': milestone, 'name': target.name, 'image_url': target.image_url,
                               'date': change.created_at.date().isoformat(), 'stage': stage})
                if len(result) >= limit:
                    return result
    return result
