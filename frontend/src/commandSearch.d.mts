export type Command={id:string;label:string;kind?:string;keywords?:string;group?:string;needsCharacter?:boolean;disabled?:boolean;image?:string|null};
export function commandResults(input:{actions:Command[];creatures?:Command[];bosses?:Command[];query?:string;hasCharacter?:boolean}):Command[];
export function editableTarget(target:EventTarget|null):boolean;
export function isHuntReport(text:string):boolean;
