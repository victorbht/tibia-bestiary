export type MarketClock={source?:string;timestamp_precision?:string;observed_at:string};
export function systemQuote(q:MarketClock):boolean;
export function quoteDateTime(q:MarketClock):string;
export function quoteTime(q:MarketClock,now?:number):string;
export function quoteTimeDetail(q:MarketClock):string;
