import type {MarketAsset,MarketQuote} from './MarketPulse';
export type BoardSort='name'|'world'|'bid'|'ask'|'date'|'variation';
export type ChangeSide='buy_change'|'sell_change';
export type BoardRow={key:string;name:string;quote:MarketQuote};
export type BoardFilters={world?:string;side?:ChangeSide;direction?:'all'|'up'|'down';minPercent?:number;hours?:number;now?:number};
export function marketBoardWorlds(assets:MarketAsset[]):string[]{
 const worlds=new Map<string,string>();
 for(const asset of assets)for(const q of asset.markets)if(!q.cleared&&q.world&&(q.buy_offer!=null||q.sell_offer!=null))worlds.set(q.world.toLowerCase(),q.world);
 return [...worlds.values()].sort((a,b)=>a.localeCompare(b,'pt-BR'));
}
export function marketBoardRows(assets:MarketAsset[],query='',fresh=false,filters:BoardFilters={}):BoardRow[]{
 const needle=query.trim().toLocaleLowerCase('pt-BR'),side=filters.side??'buy_change',cutoff=filters.hours?(filters.now??Date.now())-filters.hours*3600000:null;
 return assets.flatMap(asset=>asset.markets.filter(q=>{
  if(q.cleared||!q.world||(q.buy_offer==null&&q.sell_offer==null)||(fresh&&q.stale)||!asset.name.toLocaleLowerCase('pt-BR').includes(needle))return false;
  if(filters.world&&q.world.toLowerCase()!==filters.world.toLowerCase())return false;
  if(cutoff!=null&&(!Number.isFinite(Date.parse(q.observed_at))||Date.parse(q.observed_at)<cutoff))return false;
  const change=q[side];
  if(filters.direction==='up'&&!(change&&change.delta>0)||filters.direction==='down'&&!(change&&change.delta<0))return false;
  if((filters.minPercent??0)>0&&!(change?.percent!=null&&Math.abs(change.percent)>=filters.minPercent!))return false;
  return true;
 }).map(quote=>({key:asset.key,name:asset.name,quote})));
}
export function sortMarketRows(rows:BoardRow[],sort:BoardSort,desc=false,side:ChangeSide='buy_change'):BoardRow[]{
 const value=(row:BoardRow)=>sort==='name'?row.name:sort==='world'?row.quote.world:sort==='bid'?row.quote.buy_offer:sort==='ask'?row.quote.sell_offer:sort==='variation'?(row.quote[side]?.percent==null?null:Math.abs(row.quote[side]!.percent!)):Date.parse(row.quote.observed_at);
 return [...rows].sort((a,b)=>{const x=value(a),y=value(b);if(x==null)return y==null?0:1;if(y==null)return -1;const order=typeof x==='number'&&typeof y==='number'?x-y:String(x).localeCompare(String(y),'pt-BR');return (desc?-order:order)||a.key.localeCompare(b.key)||a.quote.world.localeCompare(b.quote.world)});
}
