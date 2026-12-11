export type Valuation = 'npc' | 'market' | 'best';
export type ItemPrices = { unit_npc_value?: number | null; unit_market_value?: number | null };
export function unitLootValue(item: ItemPrices, reference: Valuation): number | null {
  const valid = (value: number | null | undefined) => typeof value === 'number' && Number.isFinite(value) && value >= 0 ? value : null;
  const npc = valid(item.unit_npc_value), market = valid(item.unit_market_value);
  if (reference === 'npc') return npc;
  if (reference === 'market') return market;
  return npc === null ? market : market === null ? npc : Math.max(npc, market);
}
export const valuationLabels = { npc: 'NPC', market: 'Referência de market', best: 'Maior referência' };

export function highlightLootValues<T extends ItemPrices & {amount:number;relevance?:{key:string;label:string;detail:string;source_url:string}[]}>(items:T[]) {
  const totals=items.map(item=>{const price=unitLootValue(item,'best');return price===null?null:price*item.amount;});
  const total=totals.reduce<number>((sum,value)=>sum+(value??0),0);
  return items.map((item,i)=>{const value=totals[i];const tags=(item.relevance??[]).filter(tag=>tag.key!=='loot_value');
    if(value!==null&&value>0&&(value>=10000||total>0&&value/total>=.05))tags.push({key:'loot_value',label:'Destaque de loot',detail:'Valor bruto estimado ≥ 10.000 gp ou ≥ 5% do loot com referência de valor. Não é profit líquido.',source_url:''});
    return {...item,relevance:tags,is_relevant:tags.length>0};
  });
}
