export type ShareResult={valid:boolean;minimum:number;maximum:number;lowest:number;highest:number};
export function shareRange(level:number){
 if(!Number.isSafeInteger(level)||level<1||level>1_000_000)throw new Error('Informe um nível inteiro entre 1 e 1.000.000.');
 return {minimum:Math.ceil(level*2/3),maximum:Math.floor(level*3/2)};
}
export function partyShare(levels:number[]):ShareResult{
 if(levels.length<2)throw new Error('Informe pelo menos dois integrantes.');
 levels.forEach(shareRange);
 const lowest=Math.min(...levels),highest=Math.max(...levels);
 return {valid:lowest*3>=highest*2,lowest,highest,minimum:Math.ceil(highest*2/3),maximum:Math.floor(lowest*3/2)};
}
