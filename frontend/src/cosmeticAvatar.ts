import manifest from './questCosmeticSprites.json';
const entries=Object.values(manifest).flat();
const sprites=import.meta.glob<string>('./assets/quest-cosmetics/*.png',{eager:true,query:'?inline',import:'default'});
export function cosmeticAvatar(cosmetics:unknown,gender:unknown){
 const data=cosmetics as {avatar?:string;rewards?:Record<string,{status?:string}>}|null;
 if(!data?.avatar||data.rewards?.[data.avatar]?.status!=='owned'||gender!=='male'&&gender!=='female')return null;
 const reward=entries.find(r=>r.kind==='outfit'&&r.source.split('/').pop()===data.avatar);
 if(!reward)return null;
 const file=(reward.sprites as Record<string,string>)[gender],src=sprites[`./assets/quest-cosmetics/${file}`];
 return src?{name:reward.name,src}:null;
}
