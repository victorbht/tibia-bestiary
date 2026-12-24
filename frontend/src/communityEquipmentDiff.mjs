import {equipmentSlots} from './equipment.mjs';
const normalized=item=>!item||item.enabled===false?null:{name:(item.catalog_name||item.name).trim().toLowerCase(),tier:item.tier??0,imbuements:(item.imbuements??[]).map(i=>`${i.name}:${i.rank}`).sort()};
export function equipmentSlotDifferences(mine,theirs){return equipmentSlots.map(([slot,label])=>({slot,label,changed:JSON.stringify(normalized(mine?.slots?.[slot]))!==JSON.stringify(normalized(theirs?.slots?.[slot]))}));}
