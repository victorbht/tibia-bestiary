export type StaminaAlarm={version:number;id:string;current:number;delay:number;started_at:number;ready_at:number;sound:boolean;fired_at:number|null};
export const STAMINA_ALARM_KEY:string;
export function createStaminaAlarm(current:number,delay:number,now?:number,sound?:boolean):StaminaAlarm;
export function readStaminaAlarm(raw:string|null):StaminaAlarm|null;
export function remainingSeconds(alarm:StaminaAlarm,now?:number):number;
export function countdown(seconds:number):string;
