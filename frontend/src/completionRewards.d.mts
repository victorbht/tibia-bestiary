export type CompletionBatch={key:string;event_id:number;character_id:number;character_name:string;catalog:'bestiary'|'bosstiary';total_before:number;total_after:number;completion_points:number;other_points:number;entries:{id:number;name:string;image_url?:string|null;points:number}[]};
export function completionBatches(value:unknown):CompletionBatch[];
export function publishCompletionRewards(path:string,method:string|undefined,response:unknown):void;
