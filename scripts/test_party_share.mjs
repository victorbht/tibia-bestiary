import{test}from'node:test';import assert from'node:assert/strict';
import{shareRange}from'../frontend/src/partyShareMath.ts';
test('single-level range includes exact bounds and rounds fractional minimum up',()=>{
 assert.deepEqual(shareRange(100),{minimum:67,maximum:150});
 assert.deepEqual(shareRange(150),{minimum:100,maximum:225});
 assert.deepEqual(shareRange(151),{minimum:101,maximum:226});
 assert.deepEqual(shareRange(1),{minimum:1,maximum:1});
});
test('both advertised endpoints satisfy the rule and adjacent outside levels do not',()=>{
 for(const level of [1,2,99,100,101,150,151,300,1000000]){
  const{minimum,maximum}=shareRange(level);
  assert.ok(minimum*3>=level*2);assert.ok(level*3>=maximum*2);
  if(minimum>1)assert.ok((minimum-1)*3<level*2);
  assert.ok(level*3<(maximum+1)*2);
 }
});
test('blank, fractional and invalid levels cannot produce a range',()=>{
 for(const value of [0,-1,NaN,Infinity,1.5,1000001,'',undefined])assert.throws(()=>shareRange(value));
});
