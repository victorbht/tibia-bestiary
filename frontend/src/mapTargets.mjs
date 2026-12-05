export const mapNameKey=name=>name.normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toLowerCase();
export function closestMapIds(rows,limit=10){return new Set(rows.filter(r=>r.kills>0&&!r.completed&&r.kills_required>r.kills).sort((a,b)=>(a.kills_required-a.kills)-(b.kills_required-b.kills)||a.name.localeCompare(b.name)).slice(0,limit).map(r=>r.creature_id));}
export function pointTargets(point,indexed,weekly,objectives,close){
 const rows=new Map();for(const spot of point.spots)for(const c of spot.creatures){const row=indexed.get(mapNameKey(c.name));if(row)rows.set(row.creature_id,row)}
 const all=[...rows.values()];return {weekly:all.filter(r=>weekly.has(r.creature_id)),objectives:all.filter(r=>objectives.has(r.creature_id)),close:all.filter(r=>close.has(r.creature_id))};
}
export function coveredTargetIds(points,indexed,ids){const result=new Set();for(const p of points)for(const s of p.spots)for(const c of s.creatures){const r=indexed.get(mapNameKey(c.name));if(r&&ids.has(r.creature_id))result.add(r.creature_id)}return result;}
