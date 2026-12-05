import{test}from'node:test';import assert from'node:assert/strict';
import{staminaClock,staminaRecovery}from'../frontend/src/staminaMath.ts';
test('the 39h boundary splits normal and bonus recovery and adds the wait once',()=>{
 const result=staminaRecovery(38*60,42*60);
 assert.equal(result.regular,60);assert.equal(result.bonus,180);
 assert.equal(result.regularOffline,180);assert.equal(result.bonusOffline,1080);
 assert.equal(result.offline,1270);
 assert.equal(staminaRecovery(39*60,42*60).offline,1090);
});
test('a reached or lower target never adds wait or negative recovery',()=>{
 assert.equal(staminaRecovery(42*60,42*60).offline,0);
 assert.equal(staminaRecovery(40*60,39*60).offline,0);
 assert.equal(staminaRecovery(39*60+45,42*60).offline,820);
 assert.equal(staminaRecovery(0,1,0).offline,3);
});
test('invalid clock entries cannot exceed 42h or silently change the calculation',()=>{
 assert.equal(staminaClock(42,0),2520);
 for(const pair of [[42,1],[43,0],[0,60],[-1,0],[39.5,0],[NaN,0]])assert.throws(()=>staminaClock(...pair));
 assert.throws(()=>staminaRecovery(0,2521));assert.throws(()=>staminaRecovery(0,2500,-1));
});
