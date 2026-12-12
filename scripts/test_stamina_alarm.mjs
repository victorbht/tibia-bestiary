import{test}from'node:test';import assert from'node:assert/strict';
import{createStaminaAlarm,readStaminaAlarm,remainingSeconds,countdown}from'../frontend/src/staminaAlarmMath.mjs';
const now=1000000;
test('full alarm uses 3/6 recovery rates with the initial wait once',()=>{
 assert.equal(createStaminaAlarm(39*60,10,now).ready_at,now+1090*60000);
 assert.equal(createStaminaAlarm(38*60,10,now).ready_at,now+1270*60000);
 assert.equal(createStaminaAlarm(41*60+59,0,now).ready_at,now+6*60000);
 assert.throws(()=>createStaminaAlarm(2520,10,now));
 assert.throws(()=>createStaminaAlarm(-1,10,now));
 assert.throws(()=>createStaminaAlarm(2400,NaN,now));
});
test('persisted deadline does not move after reopening or later checks',()=>{
 const alarm=createStaminaAlarm(2519,10,now,false),restored=readStaminaAlarm(JSON.stringify(alarm));
 assert.deepEqual(restored,alarm);assert.equal(remainingSeconds(restored,now+60000),900);
 assert.equal(remainingSeconds(restored,alarm.ready_at+10000),0);assert.equal(alarm.ready_at,restored.ready_at);
 const fired={...alarm,fired_at:alarm.ready_at+500};assert.deepEqual(readStaminaAlarm(JSON.stringify(fired)),fired);
});
test('invalid or altered saved alarms are ignored',()=>{
 for(const input of [null,'bad','{}','null',JSON.stringify({...createStaminaAlarm(2519,10,now),ready_at:now+1}),JSON.stringify({...createStaminaAlarm(2519,10,now),fired_at:now})])assert.equal(readStaminaAlarm(input),null);
 assert.equal(countdown(0),'00:00:00');assert.equal(countdown(360061),'100:01:01');
});
