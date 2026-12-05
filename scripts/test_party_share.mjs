import{test}from'node:test';import assert from'node:assert/strict';
import{shareRange,partyShare}from'../frontend/src/partyShareMath.ts';
test('official two-thirds boundary is inclusive and fractional minimum rounds up',()=>{
 assert.deepEqual(shareRange(100),{minimum:67,maximum:150});
 assert.equal(partyShare([200,300]).valid,true);
 assert.equal(partyShare([199,300]).valid,false);
 assert.equal(partyShare([100,151]).valid,false);
 assert.equal(partyShare([101,151]).valid,true);
 assert.deepEqual(shareRange(1),{minimum:1,maximum:1});
});
test('every party member constrains the possible newcomers regardless of order',()=>{
 const a=partyShare([150,110,100]);assert.equal(a.valid,true);assert.equal(a.minimum,100);assert.equal(a.maximum,150);
 assert.deepEqual(partyShare([100,150,110]),a);
 assert.equal(partyShare([100,101,152]).valid,false);
});
test('invalid or incomplete levels cannot appear as eligible',()=>{
 for(const value of [0,-1,NaN,Infinity,1.5,1000001])assert.throws(()=>shareRange(value));
 assert.throws(()=>partyShare([100]));assert.throws(()=>partyShare([100,0]));
});
