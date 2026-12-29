const natural=value=>Number.isSafeInteger(value)&&value>=0;
export function completionBatches(value){
 if(!Array.isArray(value))return[];
 return value.filter(row=>row&&['bestiary','bosstiary'].includes(row.catalog)&&natural(row.event_id)&&row.event_id>0&&natural(row.character_id)&&row.character_id>0&&typeof row.character_name==='string'&&row.character_name.trim()&&natural(row.total_before)&&natural(row.total_after)&&natural(row.completion_points)&&Number.isSafeInteger(row.other_points)&&Array.isArray(row.entries)&&row.entries.length>0&&row.entries.every(item=>item&&natural(item.id)&&item.id>0&&typeof item.name==='string'&&natural(item.points))&&new Set(row.entries.map(item=>item.id)).size===row.entries.length&&row.entries.reduce((sum,item)=>sum+item.points,0)===row.completion_points&&row.total_after-row.total_before===row.completion_points+row.other_points).map(row=>({...row,key:`${row.character_id}:${row.event_id}:${row.catalog}`}));
}
export function publishCompletionRewards(path,method,response){
 const match=/^\/characters\/(\d+)\/(bestiary\/\d+|bosstiary\/\d+|hunt-analyser\/import)$/.exec(path);
 if(!match||!['PATCH','POST'].includes((method??'GET').toUpperCase()))return;
 const batches=completionBatches(response?.completion_rewards).filter(row=>row.character_id===Number(match[1]));
 if(batches.length)window.dispatchEvent(new CustomEvent('tracker:completion-rewards',{detail:batches}));
}
