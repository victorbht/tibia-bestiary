import{itemKey,scrollKey,tiers}from'./imbuementCosts.ts';
import type{ImbuementRecipe}from'./imbuementRecipes';
export type ImbuementQuote={item_name:string;world:string;sell_offer:number|null;observed_at:string;source?:string;timestamp_precision?:string;latest_availability_state?:string};
export const marketReferenceKey=(name:string)=>name.trim().toLowerCase().replace(/^(?:a|an|some)\s+/,'');
export function imbuementMarketFields(recipe:ImbuementRecipe,tier:number){
 return [...recipe.materials.slice(0,tier+1).map(m=>({name:m.name,key:itemKey(m.name)})),{name:`${tiers[tier].name} ${recipe.name} Scroll`,key:scrollKey(recipe.name,tier)},...(recipe.goldTokens?[{name:'Gold Token',key:'gold-token'}]:[])];
}
export function recentImbuementQuotes(rows:ImbuementQuote[],world:string,now=Date.now(),maxAgeHours:number|null=24){
 const result:Record<string,ImbuementQuote>={};
 const latest:Record<string,ImbuementQuote>={};
 for(const quote of rows){
  const stamp=Date.parse(quote.observed_at);
  if(quote.world.toLowerCase()!==world.trim().toLowerCase()||!Number.isFinite(stamp)||(maxAgeHours!==null&&now-stamp>maxAgeHours*3600000)||stamp-now>300000)continue;
  const key=marketReferenceKey(quote.item_name);
  if(!latest[key]||stamp>=Date.parse(latest[key].observed_at))latest[key]=quote;
 }
 for(const[key,quote]of Object.entries(latest)){
  const price=quote.sell_offer;
  if(price!==null&&Number.isSafeInteger(price)&&price>0&&price<=1000000000)result[key]=quote;
 }
 return result;
}
export function applyImbuementQuotes(prices:Record<string,string>,fields:{name:string;key:string}[],quotes:Record<string,ImbuementQuote>){
 const next={...prices};let count=0;
 for(const field of fields){const quote=quotes[marketReferenceKey(field.name)];if(quote){next[field.key]=String(quote.sell_offer);count++}}
 return{prices:next,count};
}
