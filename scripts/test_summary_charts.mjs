import{test}from'node:test';import assert from'node:assert/strict';
import{charmComposition,weeklyChartData,calendarDay}from'../frontend/src/summaryCharts.mjs';
const week=()=>({timezone:'UTC',date_basis:'imported_at',today:'2026-12-30',start:'2026-12-28',end:'2027-01-03',total_valid_kills:17,known:true,hunts:2,days:['2026-12-28','2026-12-29','2026-12-30','2026-12-31','2027-01-01','2027-01-02','2027-01-03'].map((date,i)=>({date,valid_kills:i>2?null:[10,0,7][i],future:i>2,known:true,hunts:i===0||i===2?1:0}))});
test('charm composition uses point amounts, without assigning a fixed reward to Wardens',()=>{assert.deepEqual(charmComposition(601,561,40),{total:601,base:561,echo:40,known:true,basePercent:561/601*100,echoPercent:40/601*100});assert.equal(charmComposition(0,0,0).known,true);for(const args of [[601,null,40],[601,561,5],[601,-1,602],[601,561,undefined]]){const data=charmComposition(...args);assert.equal(data.known,false);assert.equal(data.base,null);assert.equal(data.echoPercent,0)}});
test('weekly series preserves zeros, future days, cross-year dates and exact totals',()=>{const raw=week(),before=JSON.stringify(raw),data=weeklyChartData(raw);assert.equal(data.total,17);assert.equal(data.days[1].valid_kills,0);assert.equal(data.days[3].valid_kills,null);assert.equal(data.days[2].today,true);assert.equal(data.days[6].label,'Dom');assert.equal(JSON.stringify(raw),before);assert.throws(()=>weeklyChartData({...raw,total_valid_kills:99}));assert.throws(()=>weeklyChartData({...raw,days:raw.days.slice(1)}));});
test('partial known subtotals remain partial and date rollover follows the chosen timezone',()=>{const raw=week();raw.known=false;raw.days[0].known=false;assert.equal(weeklyChartData(raw).known,false);assert.equal(calendarDay(new Date('2026-12-29T01:00:00Z'),'America/Sao_Paulo'),'2026-12-28');assert.equal(calendarDay(new Date('2026-12-29T01:00:00Z'),'UTC'),'2026-12-29')});

const metricWeek=(previous=false)=>{
 const data=week();
 if(previous){data.start='2026-12-21';data.end='2026-12-27';data.today='2026-12-23';data.days=data.days.map(row=>({...row,date:new Date(new Date(row.date+'T12:00:00Z').valueOf()-7*86400000).toISOString().slice(0,10)}))}
 data.days=data.days.map((row,i)=>({...row,xp_gain:row.future?null:i===0?1000:i===2?2000:0,xp_known:true,profit:row.future?null:i===0?-100:i===2?200:0,profit_known:true,xp_known_hunts:row.hunts,profit_known_hunts:row.hunts}));
 data.metrics={valid_kills:{total:17,known:true},xp_gain:{total:3000,known:true},profit:{total:100,known:true}};
 return data;
};
const{weeklyMetricData}=await import('../frontend/src/summaryCharts.mjs');
test('metric switch keeps signed profits, exact XP Gain and matching previous weekdays',()=>{
 const raw=metricWeek();raw.previous=metricWeek(true);raw.previous.days[2].profit=-100;raw.previous.metrics.profit.total=-200;
 const before=JSON.stringify(raw),data=weeklyMetricData(raw,'profit');
 assert.equal(data.total,100);assert.equal(data.previous.total,-200);assert.equal(data.delta,300);assert.equal(data.percent,150);assert.equal(data.minimum,-100);assert.equal(data.maximum,200);assert.equal(data.zero,100/300*100);assert.equal(data.days[1].value,0);assert.equal(data.days[4].value,null);
 assert.equal(weeklyMetricData(raw,'xp_gain').total,3000);assert.equal(weeklyMetricData(raw).total,17);assert.equal(JSON.stringify(raw),before);
 assert.throws(()=>weeklyMetricData(raw,'raw_xp_gain'));
 raw.previous.start='2026-12-28';assert.throws(()=>weeklyMetricData(raw,'profit'));
});
test('partial, missing and zero prior values never produce false percentages',()=>{
 const raw=metricWeek();raw.previous=metricWeek(true);raw.previous.days.forEach(row=>{if(!row.future)row.profit=0});raw.previous.metrics.profit.total=0;
 assert.equal(weeklyMetricData(raw,'profit').delta,100);assert.equal(weeklyMetricData(raw,'profit').percent,null);
 raw.days[0].profit_known=false;raw.metrics.profit.known=false;
 assert.equal(weeklyMetricData(raw,'profit').comparable,false);assert.equal(weeklyMetricData(raw,'profit').delta,null);
 for(const row of raw.days){if(row.hunts){row.xp_gain=null;row.xp_known=false;row.xp_known_hunts=0}}
 raw.metrics.xp_gain={total:null,known:false};assert.equal(weeklyMetricData(raw,'xp_gain').total,null);
 raw.metrics.xp_gain.total=0;assert.throws(()=>weeklyMetricData(raw,'xp_gain'));
});

const{weeklyDaySummary}=await import('../frontend/src/summaryCharts.mjs');
test('daily summary reuses exact series and leaves missing values unknown',()=>{
 const raw=metricWeek();raw.days[0].since='2026-12-28T03:00:00Z';raw.days[0].until='2026-12-29T03:00:00Z';
 const before=JSON.stringify(raw),day=weeklyDaySummary(raw,'2026-12-28');assert.equal(day.hunts,1);assert.deepEqual(day.cells.map(row=>row.value),[10,1000,-100]);assert.equal(day.since,raw.days[0].since);assert.equal(JSON.stringify(raw),before);assert.equal(weeklyDaySummary(raw,'2027-01-01'),null);assert.equal(weeklyDaySummary(raw,'2026-12-20'),null);
 raw.days[0].xp_gain=null;raw.days[0].xp_known=false;raw.days[0].xp_known_hunts=0;raw.metrics.xp_gain={total:2000,known:false};assert.deepEqual(weeklyDaySummary(raw,'2026-12-28').cells[1],{key:'xp_gain',value:null,known:false});
 raw.days[0].until='not-a-date';assert.equal(weeklyDaySummary(raw,'2026-12-28').until,null);
});
