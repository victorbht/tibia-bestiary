import type {EquipmentItem,EquipmentSet,EquipmentPrice,Element,Slot} from './equipment.mjs';
import {equipmentTotals} from './equipment.mjs';
export type CatalogEquipment={name:string;classification?:number|null;attack?:number|null;elemental_attack?:Record<string,number>;slot:Slot;level:number;vocations:string[];armor:number|null;defense:number|null;defense_modifier:number|null;protections:Partial<Record<Element,number>>;imbue_slots:number|null;offhand_kind:EquipmentItem['offhand_kind'];temporary:boolean;source_url:string;checked_at:string;bonuses:string|null};
export function catalogueEquipment(item:CatalogEquipment):EquipmentItem;
export type EquipmentSuggestion={set:EquipmentSet;cost:number|null;changes:{slot:string;item:EquipmentItem;cost:number|null}[];totals:ReturnType<typeof equipmentTotals>};
export function suggestEquipment(input:{items:CatalogEquipment[];baseline?:EquipmentSet;element:Element;prices?:EquipmentPrice[];world?:string|null;budget:number}):{theoretical:EquipmentSuggestion;budget:EquipmentSuggestion;unpriced:number;baseline:ReturnType<typeof equipmentTotals>;partialBaseline:boolean;emptyBaseline:boolean};
