import{staminaRecovery,STAMINA_MAX}from'./staminaMath.ts';
export const STAMINA_ALARM_KEY='tracker:stamina-full-alarm:v1';
export function createStaminaAlarm(current,delay,now=Date.now(),sound=true){
 const recovery=staminaRecovery(current,STAMINA_MAX,delay);
 if(!recovery.missing)throw Error('Sua stamina já está cheia.');
 if(!Number.isSafeInteger(now)||now<0)throw Error('Horário inválido.');
 return{version:1,id:`${now}-${Math.random().toString(36).slice(2,10)}`,current,delay,started_at:now,ready_at:now+recovery.offline*60000,sound:!!sound,fired_at:null};
}
export function readStaminaAlarm(raw){
 try{const value=JSON.parse(raw);if(value?.version!==1||typeof value.id!=='string'||value.id.length>80||typeof value.sound!=='boolean')return null;
  const expected=createStaminaAlarm(value.current,value.delay,value.started_at,value.sound);
  if(value.ready_at!==expected.ready_at||value.fired_at!==null&&(!Number.isSafeInteger(value.fired_at)||value.fired_at<value.ready_at))return null;
  return{...expected,id:value.id,fired_at:value.fired_at};
 }catch{return null}
}
export function remainingSeconds(alarm,now=Date.now()){return Math.max(0,Math.ceil((alarm.ready_at-now)/1000))}
export function countdown(seconds){const h=Math.floor(seconds/3600),m=Math.floor(seconds%3600/60),s=seconds%60;return`${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`}
