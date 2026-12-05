export const MAP_BOUNDS = {xMin:31744,xMax:34304,yMin:30976,yMax:33024};
export const TILE_BASE = 'https://tibiamaps.github.io/tibia-map-data/';
export const EMPTY_TILE='data:image/gif;base64,R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs=';
export function floorName(z){return z===7?'Superfície':z<7?`+${7-z}`:`−${z-7}`;}
export function validPosition(x,y,z){return Number.isInteger(x)&&Number.isInteger(y)&&Number.isInteger(z)&&x>=MAP_BOUNDS.xMin&&x<MAP_BOUNDS.xMax&&y>=MAP_BOUNDS.yMin&&y<MAP_BOUNDS.yMax&&z>=0&&z<=15;}
export function tileId(x,y,z){return `${x*256}_${y*256}_${z}`;}
export function tileUrl(x,y,z){return `${TILE_BASE}mapper/Minimap_Color_${tileId(x,y,z)}.png`;}
export function coordinateHash(x,y,z,zoom=1){return `#map=${Math.round(x)},${Math.round(y)},${z},${zoom}`;}
export function parseCoordinateHash(hash){const m=/^#map=(\d+),(\d+),(\d+),(-?\d+)$/.exec(hash);if(!m)return null;const [x,y,z,zoom]=m.slice(1).map(Number);return validPosition(x,y,z)&&zoom>=-2&&zoom<=5?{x,y,z,zoom}:null;}
