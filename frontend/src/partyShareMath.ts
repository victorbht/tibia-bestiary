export function shareRange(level:number){
 if(!Number.isSafeInteger(level)||level<1||level>1_000_000)throw new Error('Informe um nível inteiro entre 1 e 1.000.000.');
 return {minimum:Math.ceil(level*2/3),maximum:Math.floor(level*3/2)};
}
