"""Audit the public catalogue only; never reads player data or a database.
Run from repository root: PYTHONPATH=backend backend/.venv311/bin/python scripts/audit_hunt_coverage.py
"""
import json
from pathlib import Path
from app.services.hunt_planner import HUNT_SPOTS
from app.services.hunt_spots import available_spots
from app.services.hunt_service import normalize_name


def coverage():
    root=Path(__file__).resolve().parents[1]
    creatures=json.loads((root/'backend/catalog.json').read_text())['creatures']
    all_names={normalize_name(c.name) for s in HUNT_SPOTS if s.confidence!='baixa' for c in s.creatures}
    verified={normalize_name(c.name) for s in available_spots() for c in s.creatures}
    missing=[];unverified=[]
    for c in creatures:
        key=normalize_name(c['name'])
        row={'name':c['name'],'class':c.get('bestiary_class')}
        if key not in all_names:missing.append(row)
        elif key not in verified:unverified.append(row)
    return {'catalog_creatures':len(creatures),'source_labelled_spots':len(available_spots()),
            'without_any_spot':sorted(missing,key=lambda r:r['name']),
            'legacy_reference_only':sorted(unverified,key=lambda r:r['name'])}


if __name__=='__main__':
    print(json.dumps(coverage(),ensure_ascii=False,indent=2))
