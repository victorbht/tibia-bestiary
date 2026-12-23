export type ReadinessStatus='ready'|'level_blocked'|'access_pending'|'conditional'|'unconfirmed';
export type BossForReadiness={name:string;required_level?:number|null;recommended_level?:number|null;appearance_types?:string[]};
export type CharacterForReadiness={id:number;level:number};
type Requirement={key:string;quest_slug:string;quest_name:string;title:string;unlocked:boolean};
export type BossQuestData={character:{id:number};quests:{slug:string;status:string}[];boss_access:Record<string,{status:string;requirements:Requirement[];conditions?:string[]}>};
export type BossReadiness={status:ReadinessStatus;level:'met'|'blocked'|'unknown';access:string;belowRecommended:boolean;missing:(Requirement&{confirmed:boolean})[];conditions:string[]};
export const readinessLabels:Record<ReadinessStatus,string>={ready:'Nível e acessos OK',level_blocked:'Falta nível',access_pending:'Faltam acessos',conditional:'Conferir condições',unconfirmed:'Não confirmados'};

export function bossReadiness(boss:BossForReadiness,character:CharacterForReadiness|null,data:BossQuestData|null):BossReadiness{
 const known=Number.isInteger(boss.required_level)&&Number(boss.required_level)>=0&&!!character&&Number.isInteger(character.level)&&character.level>0;
 const level=known?(character!.level>=boss.required_level!?'met':'blocked'):'unknown';
 const current=character&&data?.character.id===character.id?data:null;
 const entry=current?.boss_access[boss.name.toLocaleLowerCase('en')];
 const access=entry?.status??'unmapped';
 const missing=(entry?.requirements??[]).filter(r=>!r.unlocked).map(r=>({...r,confirmed:!!current?.quests.some(q=>q.slug===r.quest_slug&&q.status!=='unknown')}));
 const conditions=[...(entry?.conditions??[])];
 if(boss.appearance_types?.some(t=>t==='event'||t==='raid'))conditions.push('A aparição depende de evento ou invasão; confirme a disponibilidade no mundo.');
 // Missing metadata never means there are no requirements. Recommendations do not become gates.
 let status:ReadinessStatus='unconfirmed';
 if(level==='blocked')status='level_blocked';
 else if(missing.some(r=>r.confirmed))status='access_pending';
 else if(level==='met'&&entry&&['unlocked','conditional'].includes(access)&&missing.length===0)
  status=access==='conditional'||conditions.length>0?'conditional':'ready';
 return {status,level,access,missing,conditions,belowRecommended:!!character&&character.level>0&&typeof boss.recommended_level==='number'&&character.level<boss.recommended_level};
}
