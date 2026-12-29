"""Sourced additions, applied before access maps are built; no progress writes."""
import json
from copy import deepcopy
from pathlib import Path

DATA=json.loads((Path(__file__).resolve().parents[1]/'data/quest_requested_expansion.json').read_text())
COSMETICS=json.loads((Path(__file__).resolve().parents[1]/'data/quest_cosmetics.json').read_text())
REGIONAL=json.loads((Path(__file__).resolve().parents[1]/'data/quest_regional_expansion.json').read_text())
ROUTES=json.loads((Path(__file__).resolve().parents[1]/'data/quest_boss_routes.json').read_text())
ZAO=json.loads((Path(__file__).resolve().parents[1]/'data/quest_zao_review.json').read_text())


def expand_quests(existing):
    entries=deepcopy(list(existing))
    by_slug={q['slug']:q for q in entries}
    for addition in (*DATA['quests'],*COSMETICS['quests'],*REGIONAL['quests'],*ROUTES['quests']):
        if addition['slug'] in by_slug:raise ValueError('Duplicate quest slug: '+addition['slug'])
        entry=deepcopy(addition)
        entries.append(entry)
        by_slug[entry['slug']]=entry
    for slug,stages in DATA['extensions'].items():
        entry=by_slug[slug]
        entry['milestones'].extend(stages)
        entry['completion_uses_saved_milestones']=True
        entry['reviewed_at']=DATA['reviewed_at']
    for slug,metadata in COSMETICS['updates'].items():
        entry=by_slug[slug]
        entry.update(deepcopy(metadata))
        if 'cosmetics' not in entry['categories']:entry['categories'].append('cosmetics')
        entry['reviewed_at']=COSMETICS['reviewed_at']
    for slug,stages in REGIONAL['extensions'].items():
        entry=by_slug[slug]
        entry['milestones'].extend(deepcopy(stages))
        entry['completion_uses_saved_milestones']=True
        entry['reviewed_at']=REGIONAL['reviewed_at']
    for slug,metadata in REGIONAL['updates'].items():
        by_slug[slug].update(deepcopy(metadata))
    tides=by_slug['within-tides']
    tides['notes']='Viajar a Marapur, liberar Timira e concluir as tarefas da montanha e do casal são marcos distintos. O checklist não conta abates nem controla cooldown. Registros antigos preservam marcos salvos; novas etapas precisam de confirmação.'
    tides['categories'].append('cosmetics')
    tides['cosmetic_rewards']=['Giant Beaver · montaria, conforme as condições da recompensa']
    tides['cosmetic_source_url']='https://www.tibiawiki.com.br/wiki/Within_the_Tides_Quest'
    for slug,metadata in ROUTES['updates'].items():
        entry=by_slug[slug]
        entry.update(deepcopy(metadata))
        entry['reviewed_at']=ROUTES['reviewed_at']
    for slug,stages in ROUTES['entrances'].items():
        entry=by_slug[slug]
        entry['milestones'][0:0]=deepcopy(stages)
        entry['completion_uses_saved_milestones']=True
    for key,metadata in ROUTES['milestones'].items():
        slug,stage=key.split(':')
        entry=next(m for m in by_slug[slug]['milestones'] if m['slug']==stage)
        entry.update(deepcopy(metadata))
    for slug,metadata in ZAO['updates'].items():
        by_slug[slug].update(deepcopy(metadata))
    return tuple(entries)
