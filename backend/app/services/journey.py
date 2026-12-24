"""Private overview of existing objectives. No progression is inferred or copied."""
from sqlmodel import select
from app.models import CharacterPlanning,HuntObjective,BossObjective,WeeklyHuntTarget,PawFurProgress,QuestProgress
from app.services.bestiary_service import build_bestiary_rows
from app.services.bosstiary_service import build_bosstiary_rows
from app.services.quest_catalog import BY_SLUG
from app.services.quest_access import effective_progress
from app.services.character_cosmetics import CATALOG,saved_rewards
from app.services.paw_fur_service import PAW_FUR_TASKS

KINDS={'creature':'Bestiary','boss':'Bosstiary','weekly':'Weekly tasks','paw':'Paw and Fur','quest':'Quests e acessos','cosmetic':'Cosméticos','equipment':'Equipamentos'}


def overview(session,character):
    cid=character.id;rows=[]
    def add(kind,key,title,current,total,subtitle='',image_url=None,**action):
        current=max(0,current);total=max(1,total)
        if current>=total and not(action.get('delivery_pending')or action.get('weekly_target')):return
        rows.append({'key':f'{kind}:{key}','kind':kind,'roles':[kind],'title':title,'current':current,'total':total,'percent':round(min(100,current/total*100),1),'subtitle':subtitle,'image_url':image_url,'action':{'kind':kind,**action}})
    best={r['creature_id']:r for r in build_bestiary_rows(session,cid)}
    for model,kind in [(HuntObjective,'creature'),(WeeklyHuntTarget,'weekly')]:
        for row in session.exec(select(model).where(model.character_id==cid)).all():
            item=best.get(row.creature_id)
            if item and item['kills_required']>0:
                existing=next((r for r in rows if r['key']==f'creature:{row.creature_id}'),None)
                if existing:
                    existing['roles'].append(kind);existing['subtitle']='Favorito · Weekly · Progresso do Bestiary'
                else:
                    before=len(rows)
                    add(kind,row.creature_id,item['name'],item['kills'],item['kills_required'],('Weekly · Bestiary completo; confira a task'if item['completed']else'Weekly · Progresso do Bestiary')if kind=='weekly'else'Favorito do Bestiary',item.get('image_url'),creature_id=row.creature_id,weekly_target=kind=='weekly')
                    if len(rows)>before:rows[-1]['key']=f'creature:{row.creature_id}'
    selected=set(session.exec(select(BossObjective.boss_id).where(BossObjective.character_id==cid)).all())
    for boss in build_bosstiary_rows(session,cid):
        if boss['boss_id']not in selected:continue
        goal=next((boss[key]for key in ('stage_1_kills','stage_2_kills','stage_3_kills')if boss[key]>boss['kills']),None)
        if goal:add('boss',boss['boss_id'],boss['name'],boss['kills'],goal,'Próximo estágio',boss.get('image_url'),boss_id=boss['boss_id'])
    tasks={t.slug:t for t in PAW_FUR_TASKS}
    for row in session.exec(select(PawFurProgress).where(PawFurProgress.character_id==cid,PawFurProgress.active==True)).all():
        task=tasks.get(row.task_slug)
        if task:
            # A finished kill count remains actionable until the player delivers the task.
            if row.kills>=task.amount:add('paw',row.task_slug,task.name,row.kills,task.amount,'Kills concluídas · conferir entrega',task_slug=row.task_slug,delivery_pending=True)
            else:add('paw',row.task_slug,task.name,row.kills,task.amount,'Task ativa',task_slug=row.task_slug)
    for row in session.exec(select(QuestProgress).where(QuestProgress.character_id==cid)).all():
        quest=BY_SLUG.get(row.quest_slug)
        if not quest:continue
        status,unlocked=effective_progress(quest,row)
        if status=='in_progress':
            pending=next((m for m in quest['milestones']if m['slug']not in unlocked),None)
            if pending:add('quest',row.quest_slug,quest['name'],len(unlocked),len(quest['milestones']),pending['title'],quest_slug=row.quest_slug)
    saved=saved_rewards(character)
    for reward in CATALOG:
        state=saved.get(reward['id'],{})
        if state.get('status')in ('wanted','in_progress'):
            add('cosmetic',reward['id'],reward['name'],0,1,'Quero obter'if state['status']=='wanted'else'Em andamento',reward_id=reward['id'])
    for plan in (character.equipment or{}).get('upgrade_plans',[]):
        add('equipment',plan['id'],plan['name'],0,1,'Planejamento de compra · não altera o set ativo',plan_id=plan['id'])
    # Stable ordering, with an explicit criterion rather than an opaque score.
    rows.sort(key=lambda r:(-r['percent'],r['title'].casefold(),r['key']))
    record=session.get(CharacterPlanning,(cid,'journey'));state=record.data if record else {}
    saved_primary=state.get('primary');primary=next((r for r in rows if r['key']==saved_primary),None)
    return {'character':{'id':cid,'name':character.name},'items':rows,'primary':primary,'saved_primary':saved_primary,'primary_unavailable':bool(saved_primary and not primary),'revision':record.revision if record else 0,
            'summary':{kind:sum(kind in r['roles']for r in rows)for kind in KINDS},'next_actions':([primary]if primary else[])+[r for r in rows if not primary or r['key']!=primary['key']][:2 if primary else 3],
            'order':'Objetivo principal primeiro; demais por progresso percentual e nome. Não estima tempo de jogo nem dificuldade.'}
