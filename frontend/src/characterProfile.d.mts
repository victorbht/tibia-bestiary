export type SkillKey='sword'|'axe'|'club'|'distance'|'fist'|'shielding'|'magic_level'|'fishing';
export type CharacterSkills=Partial<Record<SkillKey,number|null>>;
export const skillDefinitions:{key:SkillKey;label:string}[];
export function cleanSkills(raw:unknown):Partial<Record<SkillKey,number>>;
export function primarySkill(vocation?:string|null,raw?:unknown):{key:SkillKey;label:string;value:number}|null;
export function genderLabel(gender?:string|null):string;
