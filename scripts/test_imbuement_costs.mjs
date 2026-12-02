import{test}from'node:test';
import assert from'node:assert/strict';
import{imbuementCosts,gpPrice,itemKey,scrollKey}from'../frontend/src/imbuementCosts.ts';
import{recipes}from'../frontend/src/imbuementRecipes.ts';
const voidRecipe=recipes.find(r=>r.name==='Void');
const prices={...Object.fromEntries(voidRecipe.materials.map(i=>[itemKey(i.name),'1000'])),'gold-token':'30000',[scrollKey('Void',2)]:'500000'};
const byKey=rows=>Object.fromEntries(rows.map(r=>[r.key,r]));
test('full material and token routes include shrine once; ready scroll does not',()=>{
 const routes=byKey(imbuementCosts(voidRecipe,2,prices));
 assert.equal(routes.materials.total,305000);
 assert.equal(routes.tokens.total,430000);
 assert.equal(routes.scroll.total,500000);
 assert.equal(routes.scroll.fee,0);
 assert.equal(routes['mixed-1'].total,340000);
 assert.equal(routes['mixed-2'].total,375000);
});
test('partial token kits can be the cheapest valid route',()=>{
 const p={...prices,[itemKey('Rope Belt')]:'10000',[itemKey('Silencer Claws')]:'1000',[itemKey('Some Grimeleech Wings')]:'100'};
 const routes=imbuementCosts(voidRecipe,2,p).filter(r=>r.total!==null).sort((a,b)=>a.total-b.total);
 assert.equal(routes[0].key,'mixed-1');
 assert.equal(routes[0].total,335500);
});
test('unknown prices do not become free and each route is independently computable',()=>{
 const r=byKey(imbuementCosts(voidRecipe,2,{'gold-token':'10000'}));
 assert.equal(r.materials.total,null);assert.equal(r.scroll.total,null);assert.equal(r.tokens.total,310000);
 assert.equal(r['mixed-2'].total,null);
 assert.equal(gpPrice(''),null);assert.equal(gpPrice(' '),null);assert.equal(gpPrice('0'),0);
});
test('recipe tiers accumulate materials and use the matching fee and tokens',()=>{
 const basic=byKey(imbuementCosts(voidRecipe,0,prices));assert.equal(basic.materials.total,32500);assert.equal(basic.tokens.total,67500);
 const intricate=byKey(imbuementCosts(voidRecipe,1,prices));assert.equal(intricate.materials.total,110000);assert.equal(intricate.tokens.total,180000);
 assert.equal(Object.keys(basic).length,3);
});
test('other imbuements never offer token or mixed routes',()=>{
 const frost=recipes.find(r=>r.name==='Frost');assert.deepEqual(imbuementCosts(frost,2,prices).map(r=>r.key),['materials','scroll']);
 assert.equal(recipes.length,24);assert.deepEqual(recipes.filter(r=>r.goldTokens).map(r=>r.name).sort(),['Strike','Vampirism','Void']);
});
test('batch multiplies all ingredients, fees and scroll counts consistently',()=>{
 const single=byKey(imbuementCosts(voidRecipe,2,prices));const batch=byKey(imbuementCosts(voidRecipe,2,prices,3));
 for(const key of Object.keys(single)){assert.equal(batch[key].total,single[key].total*3);assert.equal(batch[key].fee,single[key].fee*3);assert.equal(batch[key].tokens,single[key].tokens*3)}
});
test('invalid or enormous prices, quantities and tiers cannot produce a recommendation',()=>{
 for(const v of ['-1','NaN','Infinity','1e5','1.5','1000000001'])assert.equal(gpPrice(v),null);
 for(const q of [0,-1,1.5,1001,NaN])assert.deepEqual(imbuementCosts(voidRecipe,2,prices,q),[]);
 assert.deepEqual(imbuementCosts(voidRecipe,3,prices),[]);
});
test('price keys distinguish scroll tier and preserve shared material unit prices',()=>{
 assert.notEqual(scrollKey('Void',1),scrollKey('Void',2));
 assert.notEqual(scrollKey('Void',2),scrollKey('Strike',2));
 assert.equal(itemKey('Rope Belt'),itemKey('rope belt'));
 const p=JSON.stringify(prices);imbuementCosts(voidRecipe,2,prices);assert.equal(JSON.stringify(prices),p);
});
