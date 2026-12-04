import{test}from'node:test';import assert from'node:assert/strict';import{damageState,damageElements}from'../frontend/src/damageModifiers.ts';
test('received damage distinguishes immunity, resistance, normal damage and vulnerability',()=>{
 assert.equal(damageState(0),'immune');assert.equal(damageState(50),'resistant');assert.equal(damageState(100),'neutral');assert.equal(damageState(125),'vulnerable');assert.equal(damageState(250),'vulnerable');
});
test('missing, malformed and negative values never imply immunity or a neutral modifier',()=>{
 for(const value of [undefined,null,NaN,Infinity,-10,'100',false])assert.equal(damageState(value),'unknown');
});
test('unconfirmed values are marked instead of being presented as a certain weakness',()=>{
 for(const value of [0,50,100,120])assert.equal(damageState(value,true),'uncertain');
 assert.equal(damageState(undefined,true),'unknown');
 assert.equal(damageElements.length,7);assert.equal(new Set(damageElements.map(e=>e.key)).size,7);
});
