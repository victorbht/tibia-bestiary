import {test} from 'node:test';
import assert from 'node:assert/strict';
import {letterTemplates,buildLetter,initialLetterFields,letterRole} from '../frontend/src/letters.mjs';
import {menuLocation,visibleNavigation} from '../frontend/src/navigation.ts';
const slash=String.fromCharCode(92);
test('Praga de EK preserves the spaces, backslashes and LF line breaks in the supplied art',()=>{
 const text=buildLetter('praga-ek',{holder:'Lany Ho Ney',start:'00:00',next:''});
 assert.equal(text.split('\n')[1],'.    /       '+slash+'    PRAGA DE EK:');
 assert.equal(text.split('\n')[4],'.    '+slash+'  |||  /    vai zikar o');
 assert.equal(text.split('\n')[5],".     '-----'     seu char!");
 assert.equal(text.split('\n')[6],'=============================');
 assert.ok(text.endsWith('Hunt: Lany Ho Ney\nInicio: 00:00 | Next: '));
 assert.equal(text.includes('\\n'),false);assert.equal(text.includes('\r'),false);
});
test('all eight supplied models are distinct and generating a letter does not mutate templates',()=>{
 const before=JSON.stringify(letterTemplates);assert.equal(letterTemplates.length,8);assert.equal(new Set(letterTemplates.map(t=>t.id)).size,8);
 for(const t of letterTemplates){assert.ok(buildLetter(t.id,{holder:'Panzer Kina'}).startsWith(t.art[0]));}
 assert.equal(JSON.stringify(letterTemplates),before);
});
test('party roles follow the selected vocation without assigning every character to EK',()=>{
 const fields=initialLetterFields('Laney','Elder Druid');
 assert.equal(fields.roles.ED,'Laney');assert.equal(fields.roles.EK,'');
 const text=buildLetter('pt-pirada',fields);assert.ok(text.includes('ED: Laney'));assert.ok(!text.includes('MO:'));
 fields.roles.MO='Monk Friend';assert.ok(buildLetter('pt-pirada',fields).includes('MO: Monk Friend'));
 assert.equal(letterRole('Elite Knight'),'EK');assert.equal(letterRole('Master Sorcerer'),'MS');assert.equal(letterRole('Royal Paladin'),'RP');assert.equal(letterRole('Exalted Monk'),'MO');assert.equal(letterRole(null),'');
 assert.ok(buildLetter('team-hunt',initialLetterFields('Panzer Kina','Elite Knight')).includes('Lider: Panzer Kina [EK]'));
});
test('Cave Livre contains only its artwork, while team models retain their own field order',()=>{
 assert.equal(buildLetter('cave-livre',{holder:'Private',next:'Next Char'}),letterTemplates.find(t=>t.id==='cave-livre').art.join('\n'));
 assert.ok(buildLetter('team-hunt',{holder:'Leader',start:'12:30',next:'Next'}).endsWith('Inicio: 12:30\nNext: Next'));
 assert.ok(buildLetter('carta-pesada',{holder:'Name'}).includes('Atual: Name'));
});
test('field line breaks cannot alter the art or inject extra rows; Unicode names remain plain text',()=>{
 const text=buildLetter('praga-ek',{holder:'  Char & Friend\nInjected  ',location:'Edron\tCave',start:'',next:'Águia'});
 assert.ok(text.includes('Local: Edron Cave\nHunt: Char & Friend Injected'));
 assert.ok(text.endsWith('Inicio: 00:00 | Next: Águia'));
 assert.ok(!text.includes('&amp;'));
});
test('Letters is a searchable tool and does not require a selected character',()=>{
 assert.deepEqual(menuLocation('letters'),['Itens e ferramentas','Letters de hunt']);
 const found=visibleNavigation(true,false,'carta').flatMap(g=>g.items).find(i=>i.id==='letters');
 assert.ok(found);assert.ok(!found.needsCharacter);
});
test('right-side messages stay in a consistent column in the illustrated models',()=>{
 for(const [id,messages] of [['praga-ek',['PRAGA DE EK:','Se sumir com','essa letter,','vai zikar o','seu char!']],['carta-lambida',['NAO TOCA!','---------','Carta lambida','pelo EK!']],['nao-da-xp',['DEIXA AI!','---------','Carta nao','da XP nem','paga bless!']]]){
  const art=letterTemplates.find(t=>t.id===id).art;
  const columns=messages.map(message=>art.find(line=>line.includes(message)).indexOf(message));
  assert.equal(new Set(columns).size,1,id);
 }
});
