export const MAP_BOUNDS:{xMin:number;xMax:number;yMin:number;yMax:number};
export const TILE_BASE:string;export const EMPTY_TILE:string;
export function floorName(z:number):string;
export function validPosition(x:number,y:number,z:number):boolean;
export function tileId(x:number,y:number,z:number):string;
export function tileUrl(x:number,y:number,z:number):string;
export function coordinateHash(x:number,y:number,z:number,zoom?:number):string;
export function parseCoordinateHash(hash:string):{x:number;y:number;z:number;zoom:number}|null;
