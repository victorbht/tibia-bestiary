export function openMarket(name?:string){window.dispatchEvent(new CustomEvent('tracker:open-market',{detail:{name}}))}
