import type {Quest} from './QuestAccess';
export function questLevelState(q:Quest,level:number):'unknown'|'blocked'|'higher'|'stages'|'suitable';
export function matchesQuestLevel(q:Quest,level:number,filter:string):boolean;
export function questSearchText(q:Quest):string;
export function sortQuests(rows:Quest[],order?:string):Quest[];
