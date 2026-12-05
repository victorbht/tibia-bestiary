import {test} from 'node:test';
import assert from 'node:assert/strict';
import {floorName,validPosition,coordinateHash,parseCoordinateHash,tileId,tileUrl} from '../frontend/src/mapMath.mjs';
test('Tibia floors include seven upper floors, surface and eight underground floors',()=>{
 assert.equal(floorName(0),'+7');assert.equal(floorName(6),'+1');assert.equal(floorName(7),'Superfície');assert.equal(floorName(8),'−1');assert.equal(floorName(15),'−8');
});
test('shared coordinates roundtrip without allowing invalid floors, zooms or arbitrary values',()=>{
 const p={x:33013,y:31880,z:9,zoom:1};assert.deepEqual(parseCoordinateHash(coordinateHash(p.x,p.y,p.z,p.zoom)),p);
 for(const hash of ['#map=1,2,7,1','#map=33013,31880,16,1','#map=33013,31880,9,9','#map=33013.5,31880,9,1','#access_token=abc','#map=<script>','#map=33013,31880,9,1&foo'])assert.equal(parseCoordinateHash(hash),null,hash);
 assert.equal(validPosition(32365,32228,7),true);assert.equal(validPosition(NaN,32228,7),false);assert.equal(validPosition(34304,32228,7),false);
});
test('native map tiles use game X and Y origins, not latitude or zoom tile indices',()=>{
 assert.equal(tileId(126,125,7),'32256_32000_7');assert.equal(tileUrl(126,125,7),'https://tibiamaps.github.io/tibia-map-data/mapper/Minimap_Color_32256_32000_7.png');
});
