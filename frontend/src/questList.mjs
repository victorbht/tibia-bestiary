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
export function questSearchText(q){return clean([q.name,q.quest_log?.name,q.notes,...(q.cosmetic_rewards??[]),...(q.encounters?.groups??[]).flatMap(g=>g.creatures.map(c=>c.name)),...q.milestones.flatMap(m=>[m.title,...(m.quest_log?.missions??[]),...(m.unlocks?.hunts??[]).map(h=>h.name),...(m.unlocks?.bosses??[]).map(b=>b.name)])].join(' '));}
export function sortQuests(rows,order='level'){
 const level=q=>q.recommended_level??q.required_level??Infinity;
 return [...rows].sort((a,b)=>(order==='minimum'?(a.required_level??Infinity)-(b.required_level??Infinity)||level(a)-level(b):order==='name'?0:level(a)-level(b)||(a.required_level??Infinity)-(b.required_level??Infinity))||a.name.localeCompare(b.name,'pt-BR'));
}
