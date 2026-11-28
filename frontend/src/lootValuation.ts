export type Valuation = 'npc' | 'market' | 'best';
export type ItemPrices = { unit_npc_value?: number | null; unit_market_value?: number | null };
export function unitLootValue(item: ItemPrices, reference: Valuation): number | null {
  const valid = (value: number | null | undefined) => typeof value === 'number' && Number.isFinite(value) && value >= 0 ? value : null;
  const npc = valid(item.unit_npc_value), market = valid(item.unit_market_value);
  if (reference === 'npc') return npc;
  if (reference === 'market') return market;
  return npc === null ? market : market === null ? npc : Math.max(npc, market);
}
export const valuationLabels = { npc: 'NPC', market: 'Market médio', best: 'Maior referência' };
