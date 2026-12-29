const clean=value=>String(value??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
export function questLevelState(q,level){
 if(!level||level<=0)return 'unknown';
 if(q.required_level!=null&&q.required_level>level)return 'blocked';
 if(q.recommended_level!=null&&q.recommended_level>level)return 'higher';
 if(q.required_level==null)return 'stages';
 return 'suitable';
}
export function matchesQuestLevel(q,level,filter){
 const state=questLevelState(q,level);
 return filter==='all'||filter==='suitable'&&state==='suitable'||filter==='minimum'&&level>0&&q.required_level!=null&&q.required_level<=level||filter==='higher'&&['blocked','higher'].includes(state)||filter==='uncertain'&&['unknown','stages'].includes(state);
}
export function questSearchText(q){return clean([q.name,q.quest_log?.name,q.notes,q.guide?.purpose,q.guide?.start.npc,q.guide?.start.place,...(q.guide?.route??[]).flatMap(step=>[step.title,step.detail]),...(q.cosmetic_rewards??[]),...(q.encounters?.groups??[]).flatMap(g=>g.creatures.map(c=>c.name)),...q.milestones.flatMap(m=>[m.title,...(m.quest_log?.missions??[]),...(m.unlocks?.hunts??[]).map(h=>h.name),...(m.unlocks?.bosses??[]).map(b=>b.name)])].join(' '));}
export function questBenefits(q){
 const unique=(rows,key)=>[...new Map(rows.map(row=>[row[key].toLowerCase(),row])).values()];
 return {hunts:unique(q.milestones.flatMap(m=>m.unlocks?.hunts??[]),'slug'),bosses:unique(q.milestones.flatMap(m=>m.unlocks?.bosses??[]),'name'),cosmetics:[...new Set(q.cosmetic_rewards??[])]};
}
export function questPrerequisites(q){
 if(!q.dependencies?.length)return 'none';
 const steps=q.dependency_steps??[];
 return q.dependencies.every(key=>steps.some(s=>s.key===key&&s.unlocked))?'confirmed':'to_check';
}
export function matchesQuestGuide(q,filter){
 if(filter==='prerequisites')return questPrerequisites(q)==='to_check';
 if(filter==='confirmed')return questPrerequisites(q)==='confirmed';
 if(filter==='missing-log')return q.milestones.some(m=>!m.quest_log);
 return true;
}
export function sortQuests(rows,order='level'){
 const level=q=>q.recommended_level??q.required_level??Infinity;
 return [...rows].sort((a,b)=>(order==='minimum'?(a.required_level??Infinity)-(b.required_level??Infinity)||level(a)-level(b):order==='name'?0:level(a)-level(b)||(a.required_level??Infinity)-(b.required_level??Infinity))||a.name.localeCompare(b.name,'pt-BR'));
}
export function matchesQuestFilters(q,{category='all',level=0,levelFilter='all',view='all',status='all',guide='all'}={}){
 return (category==='all'||q.categories.includes(category))&&matchesQuestLevel(q,level,levelFilter)&&matchesQuestGuide(q,guide)&&(view==='all'||view==='progress'&&q.status==='in_progress'||view==='recommended'&&q.status!=='completed'&&q.unlocked.length<q.milestones.length)&&(status==='all'||status==='unlocked'&&q.unlocked.length>0||status==='pending'&&q.status!=='unknown'&&q.unlocked.length<q.milestones.length||status==='unknown'&&q.status==='unknown'||status==='completed'&&q.status==='completed');
}
export function searchQuests(rows,query,filters={},scope='catalog'){
 const needle=clean(query).trim();
 const matches=rows.filter(q=>!needle||questSearchText(q).includes(needle));
 const filtered=matches.filter(q=>matchesQuestFilters(q,filters));
 return {rows:needle&&scope==='catalog'?matches:filtered,total:matches.length,filteredOut:matches.length-filtered.length};
}
