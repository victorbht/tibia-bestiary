// Local, conservative OCR interpretation. No network or persistence of captured data.
export const layouts=['compact','bestiary','radial'];
export function numeric(value,signed=false){
 const text=String(value??'').trim();
 if(!new RegExp(`^${signed?'[+-]?':''}(?:\\d+|\\d{1,3}(?:[, .]\\d{3})+)$`).test(text))return null;
 const number=Number(text.replace(/[, .]/g,''));return Number.isSafeInteger(number)&&Math.abs(number)<=Number.MAX_SAFE_INTEGER?number:null;
}
export const key=value=>String(value).toLowerCase().replace(/\s*\(creature\)$/,'').replace(/\s+/g,' ').trim();
export function parseHuntOCR(text,confidence=100){
 if(!Number.isFinite(confidence)||confidence<65)return {ok:false,error:'Leitura de baixa confiança.'};
 const values={},monsters=[];let inKills=false,header=false,conflict=false;
 const labels={'raw xp gain':'raw_xp_gain','xp gain':'xp_gain','raw xp/h':'raw_xp_hour','xp/h':'xp_hour','loot':'loot','supplies':'supplies','balance':'balance'};
 for(const line of String(text).split(/\r?\n/)){
  if(/^\s*Killed Monsters\s*:?\s*$/i.test(line)){inKills=true;header=true;continue}
  if(/^\s*Looted Items\s*:?\s*$/i.test(line)){inKills=false;continue}
  const field=line.match(/^\s*(Raw XP Gain|XP Gain|Raw XP\/h|XP\/h|Loot|Supplies|Balance)\s*:\s*(.*?)\s*$/i);
  if(field){const name=labels[field[1].toLowerCase()];const n=numeric(field[2],name==='balance');if(n!==null){if(values[name]!==undefined&&values[name]!==n)conflict=true;values[name]=n}continue}
  const clock=line.match(/^\s*Session\s*:\s*(\d{1,3}):(\d{2})(?::(\d{2}))?h?\s*$/i);
  if(clock&&Number(clock[2])<60&&(!clock[3]||Number(clock[3])<60))values.duration=Number(clock[1])*3600+Number(clock[2])*60+Number(clock[3]??0);
  if(inKills){const m=line.match(/^\s*([\d][\d,. ]*)\s*[x×]\s+([a-z][a-z .'’()\-]+?)\s*$/i);if(m){const count=numeric(m[1]);if(count!==null&&count<=10000000)monsters.push({name:m[2].trim(),kills:count})}}
 }
 if(conflict||values.duration===undefined||Object.keys(values).length<3)return {ok:false,error:'Selecione o Hunt Analyser completo, com cabeçalhos e duração.'};
 if(values.loot!==undefined&&values.supplies!==undefined&&values.balance!==undefined&&values.loot-values.supplies!==values.balance)return {ok:false,error:'Loot, supplies e balance não conferem nesta leitura.'};
 if(values.balance===undefined&&values.loot!==undefined&&values.supplies!==undefined)values.balance=values.loot-values.supplies;
 return {ok:true,values,monsters,has_kills_header:header};
}
export function xpAtLevel(level){return Math.round(50*(level**3-6*level**2+17*level-12)/3)}
export function experienceProgress(total){
 if(!Number.isSafeInteger(total)||total<0||total>=xpAtLevel(10001))return null;
 let lo=1,hi=10000;while(lo<hi){const mid=Math.ceil((lo+hi)/2);if(xpAtLevel(mid)<=total)lo=mid;else hi=mid-1}
 const base=xpAtLevel(lo),next=xpAtLevel(lo+1);return {level:lo,percent:(total-base)/(next-base)*100,total,remaining:next-total};
}
export function parseCharacterOCR(text,confidence=100){
 if(!Number.isFinite(confidence)||confidence<65)return null;
 const matches=[...String(text).matchAll(/^\s*Experience(?:\s+Points)?\s*:?\s*([\d][\d,. ]*)\s*$/gim)];
 const totals=matches.map(m=>numeric(m[1])).filter(n=>n!==null);if(!totals.length||new Set(totals).size!==1)return null;
 const progress=experienceProgress(totals[0]);if(!progress)return null;
 const level=String(text).match(/^\s*Level\s*:?\s*(\d+)\s*$/im);if(level&&Number(level[1])!==progress.level)return null;
 return progress;
}
export function emptySession(){return {values:{},monsters:{},frames:0,lastRead:null}}
export function mergeSession(session,reading,at=Date.now()){
 if(!reading.ok)return {ok:false,session,error:reading.error};
 for(const field of ['duration','xp_gain','raw_xp_gain'])if(reading.values[field]!==undefined&&session.values[field]!==undefined&&reading.values[field]<session.values[field])return {ok:false,reset:true,session,error:'O analyser parece ter reiniciado. Encerre e revise esta sessão antes de iniciar outra.'};
 const monsters={...session.monsters};
 for(const mob of reading.monsters){const id=key(mob.name),old=monsters[id];if(old&&mob.kills<old.kills)return {ok:false,reset:true,session,error:'Uma contagem diminuiu. Confira a captura ou o reset do analyser.'};monsters[id]={name:mob.name,kills:Math.max(old?.kills??0,mob.kills),anchor:old?.anchor??mob.kills}}
 return {ok:true,session:{values:{...session.values,...reading.values},monsters,frames:session.frames+1,lastRead:at}};
}
export function observedProgress(session,baseline){
 const index=new Map(baseline.map(row=>[key(row.name),row]));let valid=0;
 const rows=Object.values(session.monsters).map(m=>{const row=index.get(key(m.name)),added=Math.max(0,m.kills-m.anchor);const significant=row?Math.min(added,Math.max(0,row.kills_required-row.kills)):0;valid+=significant;return {...m,added,valid:significant,known:!!row,image_url:row?.image_url??null,percent:row?.kills_required?Math.min(100,(row.kills+significant)/row.kills_required*100):null}});
 return {valid,rows:rows.sort((a,b)=>b.valid-a.valid||b.added-a.added||a.name.localeCompare(b.name))};
}
export function reviewText(session,start,end){
 if(!start||!end||!Number.isFinite(Date.parse(start))||!Number.isFinite(Date.parse(end))||Date.parse(start)>=Date.parse(end))throw Error('Informe os horários reais de início e fim.');
 const stamp=v=>v.slice(0,10)+', '+v.slice(11).padEnd(8,':00').slice(0,8);
 const v=session.values;const lines=[`Session data: From ${stamp(start)} to ${stamp(end)}`];
 const fields={raw_xp_gain:'Raw XP Gain',xp_gain:'XP Gain',loot:'Loot',supplies:'Supplies',balance:'Balance'};
 for(const [field,label]of Object.entries(fields))if(v[field]!==undefined)lines.push(`${label}: ${v[field]}`);
 lines.push('Killed Monsters:',...Object.values(session.monsters).map(m=>`  ${m.kills}x ${m.name}`));return lines.join('\n');
}
export function demoSession(tick=0){const s=emptySession();s.values={duration:2400+tick*5,raw_xp_gain:1200000+tick*2500,xp_gain:1800000+tick*3750,raw_xp_hour:1800000,loot:312000+tick*1200,supplies:96000+tick*300,balance:216000+tick*900};for(const [name,kills,anchor]of [['Wereboar',220,70],['Werebear',160,70],['Werebadger',120,50],['Werefox',100,50]])s.monsters[key(name)]={name,kills:kills+tick,anchor};s.frames=tick+1;s.lastRead=Date.now();return s}
