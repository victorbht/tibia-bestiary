export type LetterFields={holder:string;start:string;next:string;location:string;party:string;role:string;roles:Record<string,string>};
export const letterTemplates:{id:string;label:string;group:string;art:string[];party?:string;free?:boolean;holderLabel?:string;separateNext?:boolean}[];
export function letterRole(vocation?:string|null):string;
export function initialLetterFields(name?:string,vocation?:string|null):LetterFields;
export function buildLetter(id:string,fields?:Partial<LetterFields>):string;
