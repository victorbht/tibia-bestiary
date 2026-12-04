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

test('the most efficient type is the highest confirmed received-damage percentage',async()=>{
 const{bestReceivedDamage}=await import('../frontend/src/damageModifiers.ts');
 assert.deepEqual(bestReceivedDamage({firePercent:120,icePercent:150,physicalPercent:100}).keys,['icePercent']);
 assert.deepEqual(bestReceivedDamage({firePercent:80,icePercent:50}).keys,['firePercent']);
});
test('ties are preserved and unconfirmed values cannot become the recommendation',async()=>{
 const{bestReceivedDamage}=await import('../frontend/src/damageModifiers.ts');
 assert.deepEqual(bestReceivedDamage({firePercent:120,icePercent:120,energyPercent:200},['energyPercent']).keys,['firePercent','icePercent']);
 assert.equal(bestReceivedDamage({firePercent:120}).partial,true);
});
test('unknown data and immunity never produce an effective-damage recommendation',async()=>{
 const{bestReceivedDamage}=await import('../frontend/src/damageModifiers.ts');
 assert.deepEqual(bestReceivedDamage({firePercent:0,icePercent:0}).keys,[]);
 assert.equal(bestReceivedDamage({}).maximum,null);
 assert.deepEqual(bestReceivedDamage({firePercent:150},['firePercent']).keys,[]);
});
