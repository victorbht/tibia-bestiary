import type {Quest} from './QuestAccess';
export function questLevelState(q:Quest,level:number):'unknown'|'blocked'|'higher'|'stages'|'suitable';
export function matchesQuestLevel(q:Quest,level:number,filter:string):boolean;
export function questSearchText(q:Quest):string;
export function sortQuests(rows:Quest[],order?:string):Quest[];
export function questBenefits(q:Quest):{hunts:{slug:string;name:string;status:string}[];bosses:{name:string;status:string}[];cosmetics:string[]};
export function questPrerequisites(q:Quest):'none'|'confirmed'|'to_check';
export function matchesQuestGuide(q:Quest,filter:string):boolean;
