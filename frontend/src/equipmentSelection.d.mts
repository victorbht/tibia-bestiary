import type {CharacterEquipment,EquipmentItem,EquipmentSet,Slot} from './equipment.mjs';
import type {CatalogEquipment} from './equipmentSuggestions.mjs';
export function equipmentReference<T extends CatalogEquipment>(item:EquipmentItem|undefined,catalog:T[],slot:string):T|undefined;
export function equipmentPairError(weapon:CatalogEquipment|undefined,offhand:CatalogEquipment|undefined):string;
export function slotCandidates<T extends CatalogEquipment>(catalog:T[],slot:Slot|null,set:EquipmentSet|undefined):T[];
export type EquipmentUsage={validEquipment:CharacterEquipment;issues:{setId:string;slot:string;name:string;reason:string}[];rows:{slot:Slot;item:EquipmentItem;reference:CatalogEquipment}[];disabled:number;capacity:number;unknownCapacity:number;imbuements:number;tiered:number};
export function equipmentUsage(equipment:CharacterEquipment,catalog:CatalogEquipment[]):EquipmentUsage;
