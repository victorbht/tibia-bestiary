import type { ImbuementRecipe } from './imbuementRecipes';
export const tiers = [{name:"Basic", fee:7500}, {name:"Intricate", fee:60000}, {name:"Powerful", fee:250000}];
export type CostRoute = {key:string;label:string;total:number|null;tokens:number;materials:number|null;fee:number;missing:string[]};
export function gpPrice(value:unknown):number|null {
 if(typeof value!=='string'||!/^\d+$/.test(value.trim()))return null;
 const parsed=Number(value);
 return Number.isSafeInteger(parsed)&&parsed>=0&&parsed<=1_000_000_000?parsed:null;
}
export const itemKey=(name:string)=>`item:${name.toLowerCase()}`;
export const scrollKey=(name:string,tier:number)=>`scroll:${name}:${tier}`;
export function imbuementCosts(recipe:ImbuementRecipe,tier:number,prices:Record<string,string>,quantity=1):CostRoute[] {
 if(!Number.isInteger(tier)||tier<0||tier>2||!Number.isInteger(quantity)||quantity<1||quantity>1000)return [];
 const fee=tiers[tier].fee, items=recipe.materials.slice(0,tier+1);
 function materialsAfter(prefix:number) {
  const rest=items.slice(prefix),missing=rest.filter(item=>gpPrice(prices[itemKey(item.name)])===null).map(item=>item.name);
  return {cost:missing.length?null:rest.reduce((sum,item)=>sum+item.quantity*gpPrice(prices[itemKey(item.name)])!,0),missing};
 }
 const materials=materialsAfter(0),scroll=gpPrice(prices[scrollKey(recipe.name,tier)]),token=gpPrice(prices['gold-token']);
 const routes:CostRoute[]=[{key:'materials',label:'Fabricar com materiais',total:materials.cost===null?null:(materials.cost+fee)*quantity,tokens:0,materials:materials.cost===null?null:materials.cost*quantity,fee:fee*quantity,missing:materials.missing},
 {key:'scroll',label:'Comprar scroll pronto',total:scroll===null?null:scroll*quantity,tokens:0,materials:0,fee:0,missing:scroll===null?['Scroll pronto']:[]}];
 if(recipe.goldTokens){
  routes.push({key:'tokens',label:'Kit completo da Yana',total:token===null?null:((tier+1)*2*token+fee)*quantity,tokens:(tier+1)*2*quantity,materials:0,fee:fee*quantity,missing:token===null?['Gold Token']:[]});
  for(let prefix=1;prefix<=tier;prefix++){
   const rest=materialsAfter(prefix),missing=[...(token===null?['Gold Token']:[]),...rest.missing];
   routes.push({key:`mixed-${prefix}`,label:`Kit ${tiers[prefix-1].name} + materiais`,total:missing.length?null:(prefix*2*token!+rest.cost!+fee)*quantity,tokens:prefix*2*quantity,materials:rest.cost===null?null:rest.cost*quantity,fee:fee*quantity,missing});
  }
 }
 return routes;
}
