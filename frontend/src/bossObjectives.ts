export type BossStages = {boss_id:number;name:string;kills:number;stage_1_kills:number;stage_2_kills:number;stage_3_kills:number;stage_1_points:number;stage_2_points:number;stage_3_points:number};
export function nextBossStage(item:BossStages) {
 const goals=[item.stage_1_kills,item.stage_2_kills,item.stage_3_kills];
 const points=[item.stage_1_points,item.stage_2_points,item.stage_3_points];
 const index=goals.findIndex(goal=>item.kills<goal);
 if(index<0)return null;
 const previous=index>0?goals[index-1]:0;
 const goal=goals[index];
 return {stage:index+1,goal,remaining:Math.max(0,goal-item.kills),points:points[index],percent:Math.min(100,Math.max(0,(item.kills-previous)/(goal-previous)*100))};
}
export function closestBossStages<T extends BossStages>(rows:T[]) {
 return rows.filter(row=>row.kills>0&&nextBossStage(row)!==null).sort((a,b)=>{
  const first=nextBossStage(a)!,second=nextBossStage(b)!;
  return first.remaining-second.remaining||second.points-first.points||a.name.localeCompare(b.name);
 });
}

export function compareNextBossReward(a:BossStages,b:BossStages){
 const first=nextBossStage(a),second=nextBossStage(b);
 if(!first||!second)return first?-1:second?1:a.name.localeCompare(b.name,'pt-BR');
 return first.remaining-second.remaining||second.points-first.points||a.name.localeCompare(b.name,'pt-BR');
}
