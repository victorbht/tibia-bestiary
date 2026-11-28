const normalize = (value: string) => value.trim().toLowerCase().replace(/[’‘`]/g, "'");
const green = new Set(['alesar', 'yaman']);
const blue = new Set(["nah'bob", 'haroun']);
export function matchesNpcBuyer(buyers: string[] | undefined, selected: string): boolean {
  if (selected === 'all') return true;
  return (buyers ?? []).some(name => selected === 'djinn_green' ? green.has(normalize(name)) : selected === 'djinn_blue' ? blue.has(normalize(name)) : normalize(name) === normalize(selected));
}
export function djinnLabel(buyers?: string[]): string {
  const hasGreen = matchesNpcBuyer(buyers, 'djinn_green'), hasBlue = matchesNpcBuyer(buyers, 'djinn_blue');
  return hasGreen && hasBlue ? 'Djinn verdes ou azuis' : hasGreen ? 'Djinn verdes · Alesar / Yaman' : hasBlue ? "Djinn azuis · Nah’Bob / Haroun" : '';
}
export function preferredNpcGroup(buyers?: string[]): string {
  if (!buyers?.length) return 'Sem comprador NPC confirmado';
  const find = (target: string) => buyers.find(name => normalize(name) === normalize(target));
  // Only group already confirmed best-price buyers; grouping never changes valuation.
  return find('Moedas') ?? find('Rashid') ?? (djinnLabel(buyers) || find('Yasir') || find('Grizzly Adams') || find('Esrik') || find('Flint') || buyers[0]);
}
