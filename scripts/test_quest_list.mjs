import {test} from 'node:test';
import assert from 'node:assert/strict';
import {questBenefits,questPrerequisites,matchesQuestGuide,questLevelState,matchesQuestLevel,sortQuests,questSearchText,searchQuests} from '../frontend/src/questList.mjs';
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
test('quest benefits deduplicate shared access relations without changing access state',()=>{
 const hunt={slug:'test-cave',name:'Cave',status:'pending'},boss={name:'Azerus',status:'unknown'};
 const row={...q('Benefits',0,80),cosmetic_rewards:['Outfit','Outfit'],milestones:[{unlocks:{hunts:[hunt],bosses:[boss]}},{unlocks:{hunts:[hunt],bosses:[boss]}}]};
 const benefits=questBenefits(row);
 assert.equal(benefits.hunts.length,1);assert.equal(benefits.hunts[0].status,'pending');
 assert.equal(benefits.bosses.length,1);assert.deepEqual(benefits.cosmetics,['Outfit']);
 assert.equal(row.milestones.length,2);
});
test('missing dependency mappings cannot be presented as confirmed',()=>{
 const row={...q('Child',0,80),dependencies:['parent:step'],dependency_steps:[]};
 assert.equal(questPrerequisites(row),'to_check');
 assert.equal(matchesQuestGuide(row,'confirmed'),false);
 assert.equal(matchesQuestGuide(row,'prerequisites'),true);
 row.dependency_steps=[{key:'parent:step',unlocked:true}];
 assert.equal(questPrerequisites(row),'confirmed');
 assert.equal(questPrerequisites({...row,dependencies:[]}),'none');
 assert.equal(matchesQuestGuide({...row,dependencies:[]},'confirmed'),false);
});
test('Quest Log coverage is per checkpoint and search includes verified starting NPCs',()=>{
 const row={...q('Guild',0,70),guide:{purpose:'Negociar com Black Bert',start:{npc:'Dorian',place:'Thais · Docas'}},milestones:[{title:'Ivory',quest_log:{missions:['Ivory Poaching']}},{title:'Final'}]};
 assert.ok(questSearchText(row).includes('dorian'));
 assert.ok(questSearchText(row).includes('black bert'));
 assert.equal(matchesQuestGuide(row,'missing-log'),true);
 row.milestones.pop();assert.equal(matchesQuestGuide(row,'missing-log'),false);
});

test('global search discovers quests beyond category and level without changing filters',()=>{
 const rows=[{...q('Oramond',0,250),unlocked:[],status:'unknown'}, {...q('20 Years a Cook',0,300),unlocked:[],status:'unknown',categories:['bosses']}];
 const filters={category:'qol',level:30,levelFilter:'suitable',view:'recommended'};
 assert.equal(searchQuests(rows,'oramond',filters).rows.length,1);
 assert.equal(searchQuests(rows,'cook',filters).rows.length,1);
 assert.equal(searchQuests(rows,'oramond',filters,'filters').rows.length,0);
 assert.equal(searchQuests(rows,'',filters).rows.length,0);
 assert.deepEqual(filters,{category:'qol',level:30,levelFilter:'suitable',view:'recommended'});
});

test('boss path search includes route landmarks without needing a boss-name match',()=>{
 const row={...q('Ordem',250,350),guide:{start:{npc:'NPC',place:'Edron'},route:[{title:'Subsolo',detail:'Vencer Dazed Leaf Golem e conferir a passagem.'}]}};
 assert.ok(questSearchText(row).includes('dazed leaf golem'));
 assert.ok(questSearchText(row).includes('subsolo'));
 assert.equal(searchQuests([row],'Dazed Leaf Golem').rows.length,1);
});
