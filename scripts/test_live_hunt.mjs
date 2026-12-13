import test from 'node:test';
import assert from 'node:assert/strict';
import{numeric,parseHuntOCR,parseCharacterOCR,experienceProgress,xpAtLevel,emptySession,mergeSession,observedProgress,reviewText}from'../frontend/src/liveHuntModel.mjs';
const report=`Session: 00:08h\nRaw XP Gain: 702\nXP Gain: 1,044\nRaw XP/h: 4,881\nLoot: 91\nSupplies: 0\nBalance: 91\nKilled Monsters:\n  18x frost troll\n  1x mammoth\nLooted Items:\n  46x gold coin`;
test('HUD parsing keeps total XP separate from XP Gain and quantity outside killed monsters',()=>{
 const r=parseHuntOCR(report,90);assert.equal(r.ok,true);assert.equal(r.values.duration,480);assert.equal(r.values.xp_gain,1044);assert.equal(r.values.raw_xp_hour,4881);assert.equal(r.monsters.length,2);
 assert.equal(numeric('1,234,567'),1234567);assert.equal(numeric('1.234.567'),1234567);assert.equal(numeric('1,5'),null);assert.equal(numeric('10O'),null);
 assert.equal(parseCharacterOCR('Level: 90\nExperience: 11,398,225',90).level,90);
 assert.equal(parseCharacterOCR('Raw XP Gain: 1,000\nXP Gain: 1,500'),null);
 assert.equal(parseCharacterOCR('Level: 1\nExperience: 11,398,225',90),null);
 assert.equal(parseCharacterOCR('Experience: 11,398,225',40),null);
});
test('experience boundaries carry levels and allow actual XP loss',()=>{
 assert.equal(xpAtLevel(1),0);assert.equal(xpAtLevel(2),100);assert.equal(xpAtLevel(8),4200);assert.equal(xpAtLevel(100),15694800);
 assert.equal(experienceProgress(xpAtLevel(100)).percent,0);assert.equal(experienceProgress(xpAtLevel(100)).level,100);
 assert.equal(experienceProgress(xpAtLevel(101)-1).level,100);assert.equal(experienceProgress(xpAtLevel(101)).level,101);
 assert.equal(experienceProgress(xpAtLevel(100)-1).level,99);assert.equal(experienceProgress(-1),null);assert.equal(experienceProgress(NaN),null);
});
test('bad confidence, conflicting labels and mismatched balance never replace last good frame',()=>{
 const first=mergeSession(emptySession(),parseHuntOCR(report),1000).session;
 for(const r of [parseHuntOCR(report,30),parseHuntOCR(report.replace('Balance: 91','Balance: 900')),parseHuntOCR(report+'\nXP Gain: 2000')]){
  const next=mergeSession(first,r,2000);assert.equal(next.ok,false);assert.equal(next.session,first);assert.equal(next.session.lastRead,1000);
 }
});
test('counters anchor the first sighting, merge scroll fragments, cap valid kills and pause on resets',()=>{
 let s=mergeSession(emptySession(),parseHuntOCR(report),1000).session;
 assert.equal(observedProgress(s,[{name:'Frost Troll',kills:498,kills_required:500}]).valid,0);
 s=mergeSession(s,parseHuntOCR(report.replace('18x','28x').replace('1x mammoth','4x mammoth')),2000).session;
 const p=observedProgress(s,[{name:'Frost Troll',kills:498,kills_required:500}]);assert.equal(p.valid,2);assert.equal(p.rows.find(r=>r.name==='frost troll').percent,100);
 const partial=mergeSession(s,parseHuntOCR(report.replace('18x frost troll','28x frost troll').replace('  1x mammoth','')),3000);
 assert.equal(Object.keys(partial.session.monsters).length,2);
 const reset=mergeSession(s,parseHuntOCR(report.replace('18x','1x')),4000);assert.equal(reset.reset,true);assert.equal(reset.session,s);
 assert.equal(mergeSession(s,parseHuntOCR(report.replace('1,044','10')),4000).reset,true);
});
test('review requires real dates and produces a cumulative editable report, not deltas or invented dates',()=>{
 const s=mergeSession(emptySession(),parseHuntOCR(report)).session;
 assert.throws(()=>reviewText(s,'',''));
 assert.throws(()=>reviewText(s,'2026-12-13T12:00','2026-12-13T11:00'));
 const text=reviewText(s,'2026-12-13T10:00','2026-12-13T10:08');
 assert.match(text,/From 2026-12-13, 10:00:00 to 2026-12-13, 10:08:00/);assert.match(text,/18x frost troll/);assert.match(text,/XP Gain: 1044/);assert.doesNotMatch(text,/gold coin/);
});
