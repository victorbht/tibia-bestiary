"""Verified entrance coordinates; no inferred coordinates for unmapped respawns."""
import json
from pathlib import Path

CATALOG = json.loads((Path(__file__).resolve().parents[1] / 'data/world_map.json').read_text(encoding='utf-8'))
# The first entrance is the planner's primary point; all entrances remain searchable.
POINTS_BY_SPOT = {}
for point in CATALOG['points']:
    for slug in point['spot_slugs']:
        POINTS_BY_SPOT.setdefault(slug, point)


def map_point_for_spot(slug):
    point = POINTS_BY_SPOT.get(slug)
    return {key: point[key] for key in ('id', 'name', 'x', 'y', 'z', 'note')} if point else None


def map_catalog():
    from app.services.hunt_spots import available_spots
    spots = {spot.slug: spot for spot in available_spots()}
    points = []
    for point in CATALOG['points']:
        linked = [{key: getattr(spots[slug], key) for key in ('slug','name','location','recommended_level','access_notes','source')} |
                  {'creatures': [{'name': c.name, 'density': c.density} for c in spots[slug].creatures]}
                  for slug in point['spot_slugs'] if slug in spots]
        if point['kind'] == 'hunt' and not linked:
            continue
        points.append({**point, 'spots': linked})
    return {'reviewed_at': CATALOG['reviewed_at'], 'points': points,
            'mapped_spots': len({spot['slug'] for point in points for spot in point['spots']}), 'total_spots': len(spots)}
