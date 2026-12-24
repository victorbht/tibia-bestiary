import {test} from 'node:test';
import assert from 'node:assert/strict';
import {questLevelState,matchesQuestLevel,sortQuests,questSearchText} from '../frontend/src/questList.mjs';
const q=(name,min,rec)=>({name,required_level:min,recommended_level:rec,milestones:[],categories:['hunts']});
test('known minimum and recommendation both matter for low-level suggestions',()=>{
 assert.equal(questLevelState(q('Low',0,25),30),'suitable');
 assert.equal(matchesQuestLevel(q('Hard',0,200),30,'suitable'),false);
 assert.equal(matchesQuestLevel(q('Hard',0,200),30,'minimum'),true);
 assert.equal(matchesQuestLevel(q('Gate',40,25),30,'suitable'),false);
 assert.equal(questLevelState(q('Gate',40,25),30),'blocked');
});
test('stage-specific and unknown levels are never advertised as suitable',()=>{
 assert.equal(questLevelState(q('Stages',null,25),30),'stages');
 assert.equal(matchesQuestLevel(q('Stages',null,25),30,'suitable'),false);
 assert.equal(matchesQuestLevel(q('Stages',null,25),30,'uncertain'),true);
 assert.equal(questLevelState(q('Low',0,25),0),'unknown');
 assert.equal(matchesQuestLevel(q('Low',0,25),0,'suitable'),false);
 assert.equal(matchesQuestLevel(q('Cosmetic',0,null),8,'suitable'),true);
});
test('level ordering puts early quests first without mutating the catalogue',()=>{
 const rows=[q('High',0,200),q('Unknown',null,null),q('Starter',0,10),q('Gate',40,60)];
 assert.deepEqual(sortQuests(rows).map(q=>q.name),['Starter','Gate','High','Unknown']);
 assert.equal(rows[0].name,'High');
 assert.deepEqual(sortQuests(rows,'minimum').map(q=>q.name),['Starter','High','Gate','Unknown']);
});
test('search includes cosmetic rewards, mission and encounter names without accents',()=>{
 const row={...q('Acesso à ilha',0,25),cosmetic_rewards:['Chapéu'],quest_log:{name:'Quest Log'},encounters:{groups:[{creatures:[{name:'Dragon'}]}]},milestones:[{title:'Missão',quest_log:{missions:['The Hat']},unlocks:{hunts:[{name:'Caverna'}],bosses:[]}}]};
 const text=questSearchText(row);
 for(const query of ['acesso a ilha','chapeu','the hat','dragon','caverna'])assert.ok(text.includes(query));
});
