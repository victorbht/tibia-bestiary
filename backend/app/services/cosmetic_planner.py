"""Read-only cosmetic plans; no inventory or quest ownership is inferred."""
import json
from datetime import datetime,timezone,timedelta
from pathlib import Path
from fastapi import HTTPException
from sqlmodel import select,func
from app.models import MarketObservation,QuestProgress
from app.services.character_cosmetics import BY_ID,saved_rewards,related_quests
from app.services.quest_catalog import BY_SLUG,MILESTONES
from app.services.quest_access import effective_progress
from app.services.item_market import canonical_item_name
from app.services.item_catalog import item_summary
from app.services.system_market_feed import utc
from app.services import community_market,system_market_feed,market_availability
from app.services.online_auth import online_enabled

RECIPES=json.loads((Path(__file__).resolve().parents[1]/'data/cosmetic_materials.json').read_text())['rewards']


def purchase_quotes(session,character,world):
    if not world:return {}
    quotes=community_market.latest(session,worlds=[world]) if online_enabled() else system_market_feed.latest(session,worlds=[world])
    # A newer personal buy-only observation never revives an older personal ask.
    personal=session.exec(select(MarketObservation).where(MarketObservation.character_id==character.id,func.lower(MarketObservation.world)==world.lower()).order_by(MarketObservation.observed_at.desc(),MarketObservation.id.desc())).all()
    seen=set()
    for row in personal:
        if row.item_name in seen:continue
        seen.add(row.item_name)
        if not row.cleared:quotes.append({'id':row.id,'item_name':row.item_name,'world':world,'sell_offer':row.sell_offer,'source':'personal','observed_at':utc(row.observed_at),'timestamp_precision':'exact'})
    snapshots=market_availability.latest(session,[world])
    return {canonical_item_name(row['item_name']):row for row in market_availability.merge_quotes(quotes,snapshots)}


def plan(session,character,reward_id,world='',target='remaining'):
    reward=BY_ID.get(reward_id)
    if not reward:raise HTTPException(404,'Recompensa não cadastrada.')
    world=' '.join((world or character.world or '').split())
    # Supports historical registered worlds, without fetching an external list per plan.
    if world and (len(world)>40 or not world.isascii() or not world.isalpha()):raise HTTPException(422,'Selecione um mundo válido.')
    recipe=RECIPES.get(reward_id)
    targets=['remaining']+list(dict.fromkeys(s['target']for s in recipe['stages'])) if recipe else ['remaining']
    if target not in targets:raise HTTPException(422,'Etapa de planejamento indisponível para esta recompensa.')
    progress={r.quest_slug:r for r in session.exec(select(QuestProgress).where(QuestProgress.character_id==character.id)).all()}
    state=saved_rewards(character).get(reward_id,{'status':'unowned','addons':[]})
    checkpoints={slug:effective_progress(q,progress.get(slug))[1]for slug,q in BY_SLUG.items()}
    def step(slug,m):
        q=BY_SLUG[slug]
        return {'quest_slug':slug,'quest_name':q['name'],'slug':m['slug'],'title':m['title'],'requirement':m['requirement'],
                'confirmed':m['slug']in checkpoints[slug],'source_url':q['source_url'],
                'required_level':q['required_level'],'level_met':None if q['required_level']is None else q['required_level']<=character.level}
    steps=[step(slug,m)for slug in reward['quests']for m in BY_SLUG[slug]['milestones']]
    # Explicit dependencies only; no entire access quest is declared finished.
    access_keys={key for q in related_quests(reward['quests']).values()for key in q['dependencies']}
    materials={};fees=0;actions=[];stages=[];selected_milestones=set();pending_milestones=set();unreviewed_stages=0
    for section in recipe['stages']if recipe else []:
        if target!='remaining' and section['target']!=target:continue
        selected_milestones.update(section['milestones'])
        target_owned=state['status']=='owned' and (section['target']=='base' or section['target']in {f'addon{a}'for a in state['addons']})
        done=target_owned or all(m in checkpoints[recipe['quest_slug']]for m in section['milestones'])
        stages.append({'target':section['target'],'label':section['label'],'confirmed':done})
        if done:continue
        if section.get('costs_reviewed')is False:unreviewed_stages+=1
        pending_milestones.update(section['milestones'])
        access_keys.update(section['access'])
        materials_delivered=all(m in checkpoints[recipe['quest_slug']]for m in section.get('material_milestones',section['milestones']))
        if not materials_delivered:fees+=section['npc_fee']
        actions.extend({'text':text,'stage':section['label']}for text in section['personal_actions'])
        for item in ([]if materials_delivered else section['items']):
            key=canonical_item_name(item['name'])
            row=materials.setdefault(key,{**item,'item_key':key,'quantity':0,'stages':[]})
            row['quantity']+=item['quantity'];row['stages'].append(section['label'])
    access=[step(MILESTONES[key][0]['slug'],MILESTONES[key][1]) for key in sorted(access_keys)if key in MILESTONES]
    quotes=purchase_quotes(session,character,world) if materials else {}
    items=[];known=fees;missing=0;stale_count=0
    for key,item in materials.items():
        quote=quotes.get(key);value=quote.get('sell_offer')if quote else None
        value=value if type(value)is int and value>0 else None
        stale=bool(quote and utc(quote['observed_at'])<datetime.now(timezone.utc)-timedelta(hours=24))
        if value is None:missing+=1
        else:known+=item['quantity']*value
        if value and stale:stale_count+=1
        items.append({**item,'image_url':item_summary(item['name']).get('image_url'),'unit_price':value,'cost':item['quantity']*value if value else None,
                      'quote':{'source':quote['source'],'observed_at':quote['observed_at'],'timestamp_precision':quote.get('timestamp_precision','exact'),'recency_label':quote.get('recency_label'),'stale':stale,'availability':quote.get('availability_state')}if quote else None})
    if recipe:steps=[s for s in steps if s['quest_slug']!=recipe['quest_slug'] or s['slug']in selected_milestones]
    pending=[s for s in steps if not s['confirmed'] and (not recipe or s['quest_slug']!=recipe['quest_slug'] or s['slug']in pending_milestones)]
    return {'reward_id':reward_id,'reward_name':reward['name'],'world':world or None,'target':target,'targets':targets,
            'materials_reviewed':bool(recipe),'source_url':recipe['source_url']if recipe else reward['source'],
            'reviewed_at':recipe['reviewed_at']if recipe else None,'note':recipe['note']if recipe else 'Materiais ainda não revisados. Consulte a fonte; não há orçamento completo para esta recompensa.',
            'steps':steps,'next_step':next((s for s in access if not s['confirmed']),None) or next(iter(pending),None),
            'access':access,'stages':stages,'personal_actions':actions,'items':items,'npc_fees':fees,
            'budget':{'known_subtotal':known,'estimated_total':known if recipe and not missing and not unreviewed_stages else None,'missing_quotes':missing,'stale_quotes':stale_count,'unreviewed_stages':unreviewed_stages,'complete':bool(recipe) and not missing and not unreviewed_stages},
            'scope':'Materiais consumidos e taxas das etapas pendentes. Não desconta estoque pessoal, entregas parciais ou parcelas; não inclui viagens, supplies nem custos de pré-requisitos.'}
