export function blessingCosts(level:number,commonCount=5,enhancedCount=2,twist=false,henricus=false){
 if(!Number.isSafeInteger(level)||level<1||level>3000||!Number.isInteger(commonCount)||commonCount<0||commonCount>5||!Number.isInteger(enhancedCount)||enhancedCount<0||enhancedCount>2) return null;
 const common=level<=30?2000:level<=120?200*(level-20):20000+75*(level-120);
 const enhanced=level<=120?common*1.3:26000+100*(level-120);
 const pvp=Math.min(50000,level<=30?2000:200*(level-20));
 const surcharge=henricus?common*commonCount*.1:0;
 return {common,enhanced,pvp,commonTotal:common*commonCount,enhancedTotal:enhanced*enhancedCount,surcharge,total:common*commonCount+enhanced*enhancedCount+(twist?pvp:0)+surcharge};
}
