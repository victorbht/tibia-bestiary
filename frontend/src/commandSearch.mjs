const clean=value=>String(value??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
export function commandResults({actions=[],creatures=[],bosses=[],query='',hasCharacter=false}){
 const needle=clean(query),matches=row=>clean([row.label,row.keywords,row.group].join(' ')).includes(needle);
 const score=row=>clean(row.label)===needle?0:clean(row.label).startsWith(needle)?1:2;
 const order=(a,b)=>score(a)-score(b)||a.label.localeCompare(b.label,'pt-BR');
 const links=actions.filter(matches).map(row=>({...row,kind:'action',disabled:row.needsCharacter&&!hasCharacter})).sort(order);
 if(!needle)return links.filter(row=>['hunt-import','dashboard','quests','hunt-history','market','preferences','characters'].includes(row.id));
 const catalogs=hasCharacter&&needle.length>=2?[...creatures.filter(matches).sort(order).slice(0,6).map(row=>({...row,kind:'creature'})),...bosses.filter(matches).sort(order).slice(0,6).map(row=>({...row,kind:'boss'}))]:[];
 return [...links.slice(0,8),...catalogs];
}
export function editableTarget(target){return !!target?.closest?.('input,textarea,select,[contenteditable]:not([contenteditable="false"]),[role="textbox"]');}
export function isHuntReport(text){return typeof text==='string'&&text.length<2000000&&/^Session data:\s*From\s/m.test(text)&&/^Killed Monsters:\s*$/m.test(text);}
