import{test}from'node:test';import assert from'node:assert/strict';
import{navigation,visibleNavigation,menuLocation,menuSurfaces,pageNavigation}from'../frontend/src/navigation.ts';
test('every function has one destination and a category',()=>{
 const ids=navigation.flatMap(g=>g.items.map(i=>i.id));assert.equal(ids.length,new Set(ids).size);
 for(const id of ids)assert.equal(menuLocation(id).length,2);
 assert.deepEqual(menuLocation('dashboard'),['Dashboard']);
 for(const id of ['journey','bestiary','bosstiary','classes','evolution','hunt-import','hunt-history','quests','hunt-objectives','boss-objectives','weekly','paw-fur','loot','imbuements','stamina','profiles','ranking','challenges','achievements','bazaar','characters','offline-import','export','changes','sync','invites','faq'])assert.ok(ids.includes(id),id);
});
test('administration never appears to ordinary members and online tools stay hidden offline',()=>{
 for(const online of [true,false])assert.ok(!visibleNavigation(online,false).some(g=>g.id==='admin'));
 const offline=visibleNavigation(false,false).flatMap(g=>g.items.map(i=>i.id));
 for(const id of ['profiles','ranking','challenges','achievements','offline-import','invites'])assert.ok(!offline.includes(id));
 assert.ok(offline.includes('quests'));assert.deepEqual(menuLocation('quests'),['Hunts e tarefas','Quests e acessos']);assert.ok(offline.includes('faq'));assert.ok(offline.includes('preferences'));assert.deepEqual(menuLocation('preferences'),['Configurações','Aparência e privacidade']);
 assert.ok(offline.includes('imbuements'));assert.ok(offline.includes('bestiary'));assert.ok(offline.includes('sync'));
 assert.ok(!visibleNavigation(true,false).flatMap(g=>g.items).some(i=>i.id==='sync'));
 assert.ok(visibleNavigation(true,true).some(g=>g.items.some(i=>i.id==='invites')));
});
test('menu search accepts accents, aliases and category names without altering the tree',()=>{
 assert.ok(visibleNavigation(true,false,'recuperacao').flatMap(g=>g.items).some(item=>item.id==='changes'));
 assert.equal(visibleNavigation(true,false,'analyser')[0].items[0].id,'hunt-import');
 assert.equal(visibleNavigation(true,false,'scroll')[0].items[0].id,'imbuements');
 assert.equal(visibleNavigation(true,false,'administração').length,0);
 assert.equal(visibleNavigation(true,false,'Progresso').length,2);
 assert.equal(visibleNavigation(true,false,'não existe').length,0);
});
test('world map remains available without a character in either account mode',()=>{
 for(const online of [true,false]){const map=visibleNavigation(online,false).flatMap(g=>g.items).find(i=>i.id==='world-map');assert.ok(map);assert.ok(!map.needsCharacter)}
 assert.deepEqual(menuLocation('world-map'),['Mundo de Tibia','Mapa interativo']);
});

test('journey is private character navigation with its own location',()=>{const item=visibleNavigation(true,false,'jornada').flatMap(g=>g.items).find(i=>i.id==='journey');assert.ok(item?.needsCharacter);assert.deepEqual(menuLocation('journey'),['Progresso','Minha jornada'])});

test('direct and grouped menus contain every authorized destination once',()=>{
 for(const online of[true,false])for(const admin of[true,false]){
  const surfaces=menuSurfaces(online,admin),all=[...surfaces.primary,...surfaces.groups.flatMap(g=>g.items),...surfaces.utility].map(i=>i.id);
  assert.equal(new Set(all).size,all.length);assert.deepEqual([...all].sort(),visibleNavigation(online,admin).flatMap(g=>g.items.map(i=>i.id)).sort());
  assert.ok(surfaces.primary.some(i=>i.id==='bestiary'));assert.ok(surfaces.primary.some(i=>i.id==='market'));
  if(!admin)assert.ok(!all.includes('invites'));
 }
 assert.equal(pageNavigation('profiles').title,'Comunidade');assert.equal(pageNavigation('preferences').title,'Configurações');
});
test('simplified menus retain searchable Portuguese names and advanced tools',()=>{
 assert.ok(menuSurfaces(true,false,'bestiário').groups.flatMap(g=>g.items).some(i=>i.id==='bestiary'));
 assert.ok(menuSurfaces(true,false,'bosstiario').groups.flatMap(g=>g.items).some(i=>i.id==='bosstiary'));
 assert.ok(menuSurfaces(true,false,'scroll').groups.flatMap(g=>g.items).some(i=>i.id==='imbuements'));
});
