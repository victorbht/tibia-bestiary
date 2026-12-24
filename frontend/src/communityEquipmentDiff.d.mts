import type {EquipmentSet,Slot} from './equipment.mjs';
export function equipmentSlotDifferences(mine:EquipmentSet|null|undefined,theirs:EquipmentSet|null|undefined):{slot:Slot;label:string;changed:boolean}[];
