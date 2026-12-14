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

test('recent tracker prices use asks, preserve manual inputs without quotes, and reject stale or cross-world data',async()=>{
 const{imbuementMarketFields,recentImbuementQuotes,applyImbuementQuotes}=await import('../frontend/src/imbuementMarketPrices.ts');
 const now=Date.parse('2026-12-14T15:00:00Z');
 const quote=(item_name,sell_offer,extra={})=>({item_name,world:'Deslumbra',buy_offer:1,sell_offer,observed_at:'2026-12-14T14:50:00Z',...extra});
 const refs=recentImbuementQuotes([quote('gold token',50000),quote('powerful void scroll',600000),quote('rope belt',1000),quote('silencer claws',900,{world:'Antica'}),quote('grimeleech wings',10,{observed_at:'2026-12-12T00:00:00Z'})],'deslumbra',now);
 const manual={untouched:'123',[itemKey('Silencer Claws')]:'77'};
 const applied=applyImbuementQuotes(manual,imbuementMarketFields(voidRecipe,2),refs);
 assert.equal(applied.count,3);assert.equal(applied.prices['gold-token'],'50000');assert.equal(applied.prices[scrollKey('Void',2)],'600000');assert.equal(applied.prices[itemKey('Silencer Claws')],'77');assert.equal(applied.prices.untouched,'123');
 assert.equal(manual['gold-token'],undefined);
});

test('a newer absence of sell offers blocks an older ask instead of becoming free',async()=>{
 const{recentImbuementQuotes}=await import('../frontend/src/imbuementMarketPrices.ts');
 const refs=recentImbuementQuotes([{item_name:'gold token',world:'Deslumbra',sell_offer:50000,observed_at:'2026-12-14T13:00:00Z'},{item_name:'gold token',world:'Deslumbra',sell_offer:null,observed_at:'2026-12-14T14:00:00Z'}],'Deslumbra',Date.parse('2026-12-14T15:00:00Z'));
 assert.equal(refs['gold token'],undefined);
});

test('reference suggestions normalize item articles and can explicitly include old hypothetical prices',async()=>{
 const{marketReferenceKey,recentImbuementQuotes,imbuementMarketFields,applyImbuementQuotes}=await import('../frontend/src/imbuementMarketPrices.ts');
 assert.equal(marketReferenceKey('Some Grimeleech Wings'),'grimeleech wings');
 const refs=recentImbuementQuotes([{item_name:'grimeleech wings',world:'Deslumbra',sell_offer:1200,observed_at:'2026-12-01T00:00:00Z'}],'Deslumbra',Date.parse('2026-12-14T15:00:00Z'),null);
 const result=applyImbuementQuotes({},imbuementMarketFields(voidRecipe,2),refs);
 assert.equal(result.prices[itemKey('Some Grimeleech Wings')],'1200');
});
