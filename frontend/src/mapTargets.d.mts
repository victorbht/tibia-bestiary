export type TargetRow={creature_id:number;name:string;kills:number;kills_required:number;completed:boolean;image_url?:string|null};
export type TargetPoint={spots:{creatures:{name:string}[]}[]};
export function mapNameKey(name:string):string;
export function closestMapIds(rows:TargetRow[],limit?:number):Set<number>;
export function pointTargets(point:TargetPoint,indexed:Map<string,TargetRow>,weekly:ReadonlySet<number>,objectives:ReadonlySet<number>,close:ReadonlySet<number>):{weekly:TargetRow[];objectives:TargetRow[];close:TargetRow[]};
export function coveredTargetIds(points:TargetPoint[],indexed:Map<string,TargetRow>,ids:ReadonlySet<number>):Set<number>;
