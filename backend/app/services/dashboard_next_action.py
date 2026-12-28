"""One conservative, read-only Bestiary target from existing curated locations."""
import re
from sqlmodel import Session, select
from app.models import BestiaryProgress, Character, Creature, QuestProgress
from app.services.bestiary_service import progress_metrics
from app.services.event_creatures import creature_events
from app.services.hunt_planner import HUNT_SPOTS
from app.services.hunt_service import normalize_name
from app.services.quest_access import effective_progress
from app.services.quest_catalog import BY_SLUG, SPOT_REQUIREMENTS, SPOT_CONDITIONS


def dashboard_next_action(session: Session, character: Character):
    empty = {'character_id': character.id, 'target': None, 'spot': None, 'reason': 'no_match'}
    if not character.level or character.level <= 0:
        return {**empty, 'reason': 'profile_missing'}
    progress = {row.creature_id: row for row in session.exec(select(BestiaryProgress).where(
        BestiaryProgress.character_id == character.id)).all()}
    quests = session.exec(select(QuestProgress).where(QuestProgress.character_id == character.id)).all()
    unlocked = set()
    for row in quests:
        definition = BY_SLUG.get(row.quest_slug)
        if definition:
            _, keys = effective_progress(definition, row)
            unlocked.update(f'{row.quest_slug}:{key}' for key in keys)
    vocation = (character.vocation or '').strip().casefold()
    mage = vocation in {'druid', 'elder druid', 'sorcerer', 'master sorcerer'}
    locations = {}
    for spot in HUNT_SPOTS:
        level = re.match(r'\s*(\d+)', spot.recommended_level)
        if (spot.confidence not in {'alta', 'média', 'media'} or not re.search(r'https?://', spot.source or '')
                or not level or int(level[1]) > character.level
                or any(tag in spot.tags for tag in ('evento sazonal', 'lightbearer', 'team', 'duo', 'world change'))
                or any(term in spot.recommended_level.casefold() for term in ('equipe', 'duo'))
                or ('mage' in spot.tags and not mage)
                or SPOT_CONDITIONS.get(spot.slug)):
            continue
        requirements = SPOT_REQUIREMENTS.get(spot.slug, ())
        if not set(requirements) <= unlocked:
            continue
        payload = {'slug': spot.slug, 'name': spot.name, 'recommended_level': spot.recommended_level,
                   'source': spot.source, 'access_status': 'unlocked' if requirements else 'unmapped'}
        for creature in spot.creatures:
            key = normalize_name(creature.name)
            current = locations.get(key)
            # Prefer a confirmed checklist access, then the conservative level reference.
            rank = (not bool(requirements), int(level[1]), spot.name)
            if current is None or rank < current[0]: locations[key] = (rank, payload)
    candidates = []
    for creature in session.exec(select(Creature)).all():
        location = locations.get(normalize_name(creature.name))
        kills = progress[creature.id].kills if creature.id in progress else 0
        if not location or creature_events(creature.name) or not creature.kills_required or creature.charm_points <= 0:
            continue
        metrics = progress_metrics(kills, creature.kills_required)
        if metrics['completed']:
            continue
        target = {'creature_id': creature.id, 'name': creature.name, 'image_url': creature.image_url,
                  'bestiary_class': creature.bestiary_class, 'difficulty': creature.difficulty,
                  'kills': kills, 'kills_required': creature.kills_required, 'charm_points': creature.charm_points,
                  **metrics}
        candidates.append(((kills <= 0, metrics['remaining_kills'], -creature.charm_points, creature.name, creature.id), target, location[1]))
    if not candidates:
        return empty
    _, target, spot = min(candidates, key=lambda row: row[0])
    return {'character_id': character.id, 'target': target, 'spot': spot, 'reason': 'started' if target['kills'] else 'new'}
