export const damageElements=[
 {key:'physicalPercent',name:'Físico',kind:'physical'},
 {key:'earthPercent',name:'Terra',kind:'earth'},
 {key:'firePercent',name:'Fogo',kind:'fire'},
 {key:'deathPercent',name:'Morte',kind:'death'},
 {key:'energyPercent',name:'Energia',kind:'energy'},
 {key:'holyPercent',name:'Sagrado',kind:'holy'},
 {key:'icePercent',name:'Gelo',kind:'ice'},
] as const;
export function damageState(value:unknown,uncertain=false){
 if(typeof value!=='number'||!Number.isFinite(value)||value<0)return 'unknown';
 if(uncertain)return 'uncertain';
 if(value===0)return 'immune';
 if(value<100)return 'resistant';
 if(value>100)return 'vulnerable';
 return 'neutral';
}
export const damageLabels={unknown:'Sem informação',uncertain:'Não confirmado',immune:'Imune',resistant:'Resistente',vulnerable:'Vulnerável',neutral:'Normal'};

export function bestReceivedDamage(values:Record<string,unknown>,uncertain:readonly string[]=[]){
 const confirmed=damageElements.filter(element=>!['unknown','uncertain'].includes(damageState(values[element.key],uncertain.includes(element.key))));
 const maximum=confirmed.length?Math.max(...confirmed.map(element=>values[element.key] as number)):null;
 const winners=maximum!==null&&maximum>0?confirmed.filter(element=>values[element.key]===maximum):[];
 return {maximum,keys:winners.map(element=>element.key),names:winners.map(element=>element.name),partial:confirmed.length<damageElements.length,allEqual:confirmed.length>1&&confirmed.every(element=>values[element.key]===maximum)};
}
