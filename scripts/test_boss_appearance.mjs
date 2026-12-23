import {test} from 'node:test';
import assert from 'node:assert/strict';
import {bossAppearanceOptions,matchesBossAppearance} from '../frontend/src/bossAppearance.mjs';
test('boss can match a mechanism, a lever and a portal without exclusive categories',()=>{
 const boss={appearance_types:['triggered','lever','portal']};
 for(const value of ['all','triggered','lever_portal'])assert.equal(matchesBossAppearance(boss,value),true);
 for(const value of ['raid','event','unknown'])assert.equal(matchesBossAppearance(boss,value),false);
});
test('missing appearance remains unknown rather than regular or lever',()=>{
 for(const boss of [{},{appearance_types:[]},{appearance_types:null}]){
  assert.equal(matchesBossAppearance(boss,'unknown'),true);
  assert.equal(matchesBossAppearance(boss,'all'),true);
  assert.equal(matchesBossAppearance(boss,'regular'),false);
 }
});
test('appearance combines with search, category and progress without changing source rows',()=>{
 const rows=[{name:'Oberon',category:'Archfoe',kills:3,appearance_types:['lever','portal']},{name:'Timira',category:'Archfoe',kills:0,appearance_types:['lever','portal']},{name:'Raid',category:'Nemesis',kills:3,appearance_types:['raid']}];
 const before=JSON.stringify(rows);
 assert.deepEqual(rows.filter(r=>r.name.includes('Ober')&&r.category==='Archfoe'&&r.kills>0&&matchesBossAppearance(r,'lever_portal')).map(r=>r.name),['Oberon']);
 assert.equal(JSON.stringify(rows),before);
 assert.equal(new Set(bossAppearanceOptions.map(([key])=>key)).size,bossAppearanceOptions.length);
});

test('lever or portal is a single group and includes either entry method once',()=>{
 const rows=[{appearance_types:['lever']},{appearance_types:['portal']},{appearance_types:['lever','portal']},{appearance_types:['triggered']}];
 assert.equal(rows.filter(r=>matchesBossAppearance(r,'lever_portal')).length,3);
 assert.equal(bossAppearanceOptions.filter(([key])=>key==='lever_portal').length,1);
 assert.equal(bossAppearanceOptions.some(([key])=>key==='lever'||key==='portal'),false);
});
