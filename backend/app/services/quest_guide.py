"""Read-only guide metadata; never infers or writes character progress."""
import json
from pathlib import Path
from app.services.quest_catalog import MILESTONES,SPOT_REQUIREMENTS,BOSS_REQUIREMENTS
from app.services.hunt_planner import HUNT_SPOTS

LOG_REFERENCES=json.loads((Path(__file__).resolve().parents[1]/'data/quest_log_references.json').read_text())
BRIEFS=json.loads((Path(__file__).resolve().parents[1]/'data/quest_briefs.json').read_text())
HUNT_NAMES={s.slug:s.name for s in HUNT_SPOTS}
BOSS_LABELS={name.casefold():name for _,entry in MILESTONES.values() for name in entry['bosses']}
# Resolve all reviewed access relations, including later catalogue expansions.
HUNTS_BY_MILESTONE={}
BOSSES_BY_MILESTONE={}
for slug,keys in SPOT_REQUIREMENTS.items():
    if slug in HUNT_NAMES:
        for key in dict.fromkeys(keys):HUNTS_BY_MILESTONE.setdefault(key,[]).append({'slug':slug,'name':HUNT_NAMES[slug]})
for name,keys in BOSS_REQUIREMENTS.items():
    for key in dict.fromkeys(keys):BOSSES_BY_MILESTONE.setdefault(key,[]).append(name)


def enrich_guide(items,unlocked,spot_access,boss_access):
    for item in items:
        brief=BRIEFS['quests'].get(item['slug'])
        item['guide']=({**brief,'reviewed_at':brief.get('reviewed_at',BRIEFS['reviewed_at'])} if brief else None)
        log=LOG_REFERENCES['quests'].get(item['slug'])
        item['quest_log']=({'name':log['name'],'source_url':log['source_url'],
            'reviewed_at':log.get('reviewed_at',LOG_REFERENCES['reviewed_at']),'text_kind':LOG_REFERENCES['text_kind']} if log else None)
        item['dependency_steps']=[{'key':key,'quest_slug':MILESTONES[key][0]['slug'],
            'quest_name':MILESTONES[key][0]['name'],'title':MILESTONES[key][1]['title'],
            'unlocked':key in unlocked}for key in item['dependencies'] if key in MILESTONES]
        for entry in item['milestones']:
            key=f"{item['slug']}:{entry['slug']}"
            entry['quest_log']=log.get('milestones',{}).get(entry['slug']) if log else None
            entry['required_level']=brief.get('milestone_levels',{}).get(entry['slug']) if brief else None
            entry['unlocks']={
                'hunts':[{**s,'status':spot_access[s['slug']]['status']}for s in HUNTS_BY_MILESTONE.get(key,[])],
                'bosses':[{'name':BOSS_LABELS.get(name,name),'status':boss_access[name]['status']}for name in BOSSES_BY_MILESTONE.get(key,[])]}
    return items
