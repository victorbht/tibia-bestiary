const validStamp=value=>typeof value==='string'&&/(?:Z|[+-]\d{2}:\d{2})$/.test(value)&&Number.isFinite(Date.parse(value));
export function readHuntHistoryFocus(value,characterId){
 if(!value||value.characterId!==characterId||!Number.isSafeInteger(characterId)||characterId<=0||!validStamp(value.since)||!validStamp(value.until)||Date.parse(value.since)>=Date.parse(value.until)||typeof value.label!=='string'||!value.label.trim()||value.label.length>160)return null;
 const base={characterId,since:value.since,until:value.until,label:value.label};
 if(value.returnTo==='dashboard'){
  if(typeof value.day!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value.day))return null;
  const parsed=new Date(value.day+'T12:00:00Z');if(!Number.isFinite(parsed.valueOf())||parsed.toISOString().slice(0,10)!==value.day||Date.parse(value.until)-Date.parse(value.since)>26*3600000)return null;
  return{...base,returnTo:'dashboard',day:value.day};
 }
 if(typeof value.spotSlug!=='string'||!value.spotSlug||value.spotSlug.length>160)return null;
 return{...base,spotSlug:value.spotSlug};
}
