import type {MarketAsset,MarketQuote} from './MarketPulse';
export type BoardSort='name'|'world'|'bid'|'ask'|'date';
export type BoardRow={key:string;name:string;quote:MarketQuote};
export function marketBoardRows(assets:MarketAsset[],query='',fresh=false):BoardRow[]{
 const needle=query.trim().toLocaleLowerCase('pt-BR');
 return assets.flatMap(asset=>asset.markets.filter(q=>!q.cleared&&!!q.world&&(q.buy_offer!=null||q.sell_offer!=null)&&(!fresh||!q.stale)&&`${asset.name} ${q.world}`.toLocaleLowerCase('pt-BR').includes(needle)).map(quote=>({key:asset.key,name:asset.name,quote})));
}
export function sortMarketRows(rows:BoardRow[],sort:BoardSort,desc=false):BoardRow[]{
 const value=(row:BoardRow)=>sort==='name'?row.name:sort==='world'?row.quote.world:sort==='bid'?row.quote.buy_offer:sort==='ask'?row.quote.sell_offer:Date.parse(row.quote.observed_at);
 return [...rows].sort((a,b)=>{const x=value(a),y=value(b);if(x==null)return y==null?0:1;if(y==null)return -1;const order=typeof x==='number'&&typeof y==='number'?x-y:String(x).localeCompare(String(y),'pt-BR');return (desc?-order:order)||a.key.localeCompare(b.key)||a.quote.world.localeCompare(b.quote.world)});
}
