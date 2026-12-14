import test from'node:test';import assert from'node:assert/strict';
import{quoteTime,quoteTimeDetail,quoteDateTime}from'../frontend/src/marketTime.mjs';
test('automatic clocks expose windows and stable approximate labels',()=>{
 const q={source:'system_capture',observed_at:'2026-12-14T10:17:35.123Z'};
 assert.equal(quoteDateTime(q),'2026-12-14T10:10:00.000Z');
 assert.equal(quoteTime(q,Date.parse('2026-12-14T10:19:59Z')),'Há menos de 10 minutos');
 assert.equal(quoteTime(q,Date.parse('2026-12-14T10:21:59Z')),'Há cerca de 10 minutos');
 assert.ok(quoteTimeDetail(q).includes('(aprox.)'));assert.ok(!quoteTimeDetail(q).includes('35'));
});
test('manual clocks remain precise and do not inherit system rounding',()=>{
 const q={source:'community',observed_at:'2026-12-14T10:17:35.123Z'};
 assert.equal(quoteDateTime(q),q.observed_at);
 assert.equal(quoteTime(q),new Date(q.observed_at).toLocaleString('pt-BR'));
 assert.ok(!quoteTimeDetail(q).includes('aprox.'));
});
