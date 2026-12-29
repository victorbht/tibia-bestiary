"""Presentation-only rewards derived from the confirmed transactional journal."""
import json
from sqlmodel import Session, select
from app.models import Character, Creature, Boss
from app.services.bestiary_service import echo_warden_points
from app.services.bosstiary_service import boss_points_earned


def completion_rewards(session: Session, character_id: int, before: dict, change) -> list[dict]:
    if change is None:
        return []
    changes = json.loads(change.changes_json)
    character = session.get(Character, character_id)
    batches = []
    for kind, model in [('bestiary', Creature), ('bosstiary', Boss)]:
        changed = [row for row in changes if row['kind'] == kind]
        if not changed:
            continue
        catalog = session.exec(select(model)).all()
        after = {key: row['state'] for key, row in before.items() if row['kind'] == kind}
        for row in changed:
            if row['after'] is None: after.pop(row['identity'], None)
            else: after[row['identity']] = row['after']
        previous = {key: row['state'] for key, row in before.items() if row['kind'] == kind}
        def points(target, state):
            kills = max(0, state.get('kills', 0))
            if kind == 'bosstiary':
                return boss_points_earned(kills, target)
            base = target.charm_points if (target.kills_required or 0) > 0 and kills >= target.kills_required else 0
            return base + (echo_warden_points(target) if state.get('echo_warden_completed') else 0)
        entries = []
        for target in catalog:
            key = f'{kind}:{target.id}'
            old, new = previous.get(key, {}), after.get(key, {})
            required = (target.kills_required or 0) if kind == 'bestiary' else target.stage_3_kills
            if required > 0 and old.get('kills', 0) < required <= new.get('kills', 0):
                # Completion base reward is separate from simultaneous Echo changes.
                reward = target.charm_points if kind == 'bestiary' else points(target, new) - points(target, old)
                entries.append({'id': target.id, 'name': target.name, 'image_url': target.image_url, 'points': reward})
        if not entries:
            continue
        start = sum(points(target, previous.get(f'{kind}:{target.id}', {})) for target in catalog)
        finish = sum(points(target, after.get(f'{kind}:{target.id}', {})) for target in catalog)
        earned = sum(row['points'] for row in entries)
        batches.append({'event_id': change.id, 'character_id': character_id, 'character_name': character.name,
                        'catalog': kind, 'total_before': start, 'total_after': finish,
                        'completion_points': earned, 'other_points': finish-start-earned,
                        'entries': sorted(entries, key=lambda row: (row['name'], row['id']))})
    return batches
