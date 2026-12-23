import type {CatalogEquipment} from './equipmentSuggestions.mjs';
export type WeaponProfile={isWeapon:boolean;usesAmmo:boolean;magic:boolean;kind:string;hands:1|2|null;range:number|null;parts:{element:string;value:number}[];attack:number|null;complete:boolean;attackModifier:number|null;damageType:string|null;damageRange:string|null};
export function weaponProfile(item:CatalogEquipment):WeaponProfile;
export function equipmentBonuses(value:string|null|undefined):{label:string;value:string|null}[];
