"""Explicit, sourced quest encounters; never derived from unlocked hunting spots."""
import json
from pathlib import Path
from sqlalchemy import func
from sqlmodel import select
from app.models import Boss

_ROOT=Path(__file__).resolve().parents[1]
ENCOUNTERS=json.loads((_ROOT/'data/quest_encounters.json').read_text())
_CREATURE_IMAGES={c['name'].casefold():c.get('image_url')for c in json.loads((_ROOT.parent/'catalog.json').read_text())['creatures']}
_BOSS_NAMES={c['name'].casefold()for q in ENCOUNTERS['quests'].values()for g in q['groups']if g['kind']=='boss'for c in g['creatures']}


def attach_encounters(items,session):
    # Existing public catalogue assets only. No external request while loading a checklist.
    boss_images={b.name.casefold():b.image_url for b in session.exec(select(Boss).where(func.lower(Boss.name).in_(_BOSS_NAMES))).all()}
    for item in items:
        reference=ENCOUNTERS['quests'].get(item['slug'])
        if reference is None:
            item['encounters']=None
            continue
        groups=[]
        for group in reference['groups']:
            images=boss_images if group['kind']=='boss'else _CREATURE_IMAGES
            groups.append({**group,'creatures':[{**c,'image_url':images.get(c['name'].casefold())}for c in group['creatures']]})
        item['encounters']={**reference,'reviewed_at':reference.get('reviewed_at',ENCOUNTERS['reviewed_at']),'groups':groups}
