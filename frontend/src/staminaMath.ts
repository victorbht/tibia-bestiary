export const STAMINA_MAX=42*60,STAMINA_BONUS_START=39*60;
export function staminaClock(hours:number,minutes:number){
 if(!Number.isSafeInteger(hours)||!Number.isSafeInteger(minutes)||hours<0||hours>42||minutes<0||minutes>59||hours*60+minutes>STAMINA_MAX)throw Error('Informe uma stamina entre 00:00 e 42:00.');
 return hours*60+minutes;
}
export function staminaRecovery(current:number,target:number,delay=10){
 if(!Number.isSafeInteger(current)||!Number.isSafeInteger(target)||current<0||target<0||current>STAMINA_MAX||target>STAMINA_MAX||!Number.isSafeInteger(delay)||delay<0||delay>1440)throw Error('Informe valores válidos para o cálculo.');
 const missing=Math.max(target-current,0);
 const regular=Math.max(Math.min(target,STAMINA_BONUS_START)-Math.min(current,STAMINA_BONUS_START),0);
 const bonus=Math.max(target-Math.max(current,STAMINA_BONUS_START),0);
 const wait=missing?delay:0;
 return{current,target,missing,regular,bonus,wait,regularOffline:regular*3,bonusOffline:bonus*6,offline:wait+regular*3+bonus*6};
}
export function staminaTime(minutes:number){return `${String(Math.floor(minutes/60)).padStart(2,'0')}:${String(minutes%60).padStart(2,'0')}`}
export function offlineTime(minutes:number){const hours=Math.floor(minutes/60),rest=minutes%60;return hours?`${hours}h${rest?String(rest).padStart(2,'0'):''}`:`${rest}min`}
