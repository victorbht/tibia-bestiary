export type CharmComposition={total:number|null;base:number|null;echo:number|null;known:boolean;basePercent:number;echoPercent:number};
export function charmComposition(total:unknown,base:unknown,echo:unknown):CharmComposition;
export type WeekDay={date:string;valid_kills:number|null;known:boolean;future:boolean;hunts:number;today:boolean;label:string;dateLabel:string};
export type WeekChart={timezone:string;date_basis:string;start:string;end:string;today:string;days:WeekDay[];total:number;known:boolean;maximum:number;total_valid_kills:number;hunts:number};
export function weeklyChartData(data:unknown):WeekChart;
export function calendarDay(now?:Date,tz?:string):string;
