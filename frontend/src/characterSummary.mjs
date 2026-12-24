import {cleanSkills} from './characterProfile.mjs';
const count=value=>Number.isFinite(value)?Math.max(0,Math.trunc(value)):0;
const optional=value=>value==null?null:count(value);
export function summaryPercent(value,total){return total>0?Math.min(100,Math.max(0,value/total*100)):0;}
export function characterSummary(raw){
 const selected=raw.cosmetics?.avatar,owned=typeof selected==='string'&&/^[a-z0-9-]+$/.test(selected)&&raw.cosmetics?.rewards?.[selected]?.status==='owned';
 const data={cosmetics:owned?{avatar:selected,rewards:{[selected]:{status:'owned'}}}:null,gender:raw.gender==='male'||raw.gender==='female'?raw.gender:null,skills:cleanSkills(raw.skills),name:String(raw.name??'Personagem'),world:raw.world?String(raw.world):null,vocation:raw.vocation?String(raw.vocation):null,
 level:count(raw.level),validKills:count(raw.validKills),requiredKills:count(raw.requiredKills),completed:count(raw.completed),totalCreatures:count(raw.totalCreatures),inProgress:count(raw.inProgress),
 charmPoints:count(raw.charmPoints),echoWardens:count(raw.echoWardens),animusMasteries:count(raw.animusMasteries),animusBonus:Number.isFinite(raw.animusBonus)?Math.min(4,Math.max(0,raw.animusBonus)):0,
 bossPoints:count(raw.bossPoints),bossPointsTotal:count(raw.bossPointsTotal),bossesCompleted:count(raw.bossesCompleted),bossesTotal:count(raw.bossesTotal),
 questsCompleted:optional(raw.questsCompleted),accessUnlocked:optional(raw.accessUnlocked),accessTotal:optional(raw.accessTotal)};
 data.validKills=Math.min(data.validKills,data.requiredKills);data.completed=Math.min(data.completed,data.totalCreatures);data.inProgress=Math.min(data.inProgress,Math.max(0,data.totalCreatures-data.completed));
 return {...data,bestiaryPercent:summaryPercent(data.validKills,data.requiredKills)};
}
export function cardFileName(name,date){const safe=String(name).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,60)||'personagem';const timestamp=new Date(date);const day=[timestamp.getFullYear(),String(timestamp.getMonth()+1).padStart(2,'0'),String(timestamp.getDate()).padStart(2,'0')].join('-');return `tibia-tracker-${safe}-${day}.png`;}
export function cardText(value,max=40){const chars=Array.from(String(value));return chars.length>max?chars.slice(0,max-1).join('')+'…':String(value);}
