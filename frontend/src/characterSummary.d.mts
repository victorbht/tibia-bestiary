export type CharacterSummary={cosmetics?:{avatar:string;rewards:Record<string,{status:string}>}|null;gender:'male'|'female'|null;skills:Record<string,number>;name:string;world:string|null;vocation:string|null;level:number;validKills:number;requiredKills:number;completed:number;totalCreatures:number;inProgress:number;charmPoints:number;echoWardens:number;animusMasteries:number;animusBonus:number;bossPoints:number;bossPointsTotal:number;bossesCompleted:number;bossesTotal:number;questsCompleted:number|null;accessUnlocked:number|null;accessTotal:number|null;bestiaryPercent:number};
export function characterSummary(raw:Record<string,unknown>):CharacterSummary;
export function summaryPercent(value:number,total:number):number;
export function cardFileName(name:string,date:string):string;
export function cardText(value:string,max?:number):string;
