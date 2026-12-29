const count=value=>Number.isSafeInteger(value)&&value>=0;
export function charmComposition(total,base,echo){
 const known=count(total)&&count(base)&&count(echo)&&base+echo===total;
 return{total:count(total)?total:null,base:known?base:null,echo:known?echo:null,known,
  basePercent:known&&total?base/total*100:0,echoPercent:known&&total?echo/total*100:0};
}
export function weeklyChartData(data){
 const iso=value=>typeof value==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(value)&&new Date(value+'T12:00:00Z').toISOString().slice(0,10)===value;
 if(!data||!iso(data.start)||!iso(data.end)||!iso(data.today)||!Array.isArray(data.days)||data.days.length!==7)throw Error('Resumo semanal inválido.');
 const start=new Date(data.start+'T12:00:00Z');if(start.getUTCDay()!==1||data.today<data.start||data.today>data.end)throw Error('Período semanal inválido.');
 const days=data.days.map((row,index)=>{
  const date=new Date(start);date.setUTCDate(date.getUTCDate()+index);const expected=date.toISOString().slice(0,10),future=expected>data.today;
  if(row.date!==expected||row.future!==future||typeof row.known!=='boolean'||!count(row.hunts)||(!future&&!count(row.valid_kills))||(future&&row.valid_kills!==null))throw Error('Dia semanal inválido.');
  return{...row,today:row.date===data.today,label:['Seg','Ter','Qua','Qui','Sex','Sáb','Dom'][index],dateLabel:date.toLocaleDateString('pt-BR',{timeZone:'UTC',day:'2-digit',month:'2-digit'})};
 });
 if(days[6].date!==data.end)throw Error('Fim de semana inválido.');
 const total=days.reduce((sum,row)=>sum+(row.valid_kills??0),0),known=days.every(row=>row.known);
 if(data.total_valid_kills!==total||data.known!==known)throw Error('Total semanal inválido.');
 return{...data,days,total,known,maximum:Math.max(1,...days.map(row=>row.valid_kills??0))};
}
export function calendarDay(now=new Date(),tz=Intl.DateTimeFormat().resolvedOptions().timeZone||'UTC'){
 const parts=Object.fromEntries(new Intl.DateTimeFormat('en-CA',{timeZone:tz,year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(now).map(p=>[p.type,p.value]));
 return `${parts.year}-${parts.month}-${parts.day}`;
}
const metricKeys=['valid_kills','xp_gain','profit'];
export function weeklyMetricData(raw,metric='valid_kills'){
 if(!metricKeys.includes(metric))throw Error('Métrica semanal inválida.');
 const period=source=>{
  const week=weeklyChartData(source),knownKey=metric==='valid_kills'?'known':metric==='xp_gain'?'xp_known':'profit_known';
  const summary=source.metrics?.[metric];
  if(!summary||typeof summary.known!=='boolean')throw Error('Resumo da métrica ausente.');
  const days=week.days.map(row=>{
   const value=row[metric],known=row[knownKey];
   if(typeof known!=='boolean'||(row.future?value!==null:value!==null&&(!Number.isSafeInteger(value)||(metric!=='profit'&&value<0)))||(!row.future&&known&&value===null))throw Error('Valor diário inválido.');
   return{...row,value,metricKnown:known};
  });
  const known=days.every(row=>row.metricKnown);
  let total=days.reduce((sum,row)=>sum+(row.value??0),0);
  if(metric!=='valid_kills'){
   const countKey=metric==='xp_gain'?'xp_known_hunts':'profit_known_hunts';
   if(days.some(row=>!count(row[countKey])||row[countKey]>row.hunts))throw Error('Cobertura semanal inválida.');
   if(source.hunts>0&&!days.some(row=>row[countKey]>0))total=null;
  }
  if(summary.known!==known||summary.total!==total)throw Error('Total da métrica inválido.');
  const minimum=Math.min(0,...days.map(row=>row.value??0)),maximum=Math.max(0,...days.map(row=>row.value??0)),span=maximum-minimum||1;
  return{...week,days,total,known,minimum,maximum,span,zero:-minimum/span*100};
 };
 const current=period(raw);let previous=null;
 if(raw.previous){
  previous=period(raw.previous);
  const shift=value=>{const d=new Date(value+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+7);return d.toISOString().slice(0,10)};
  if(shift(previous.start)!==current.start||shift(previous.today)!==current.today)throw Error('Comparação semanal inválida.');
 }
 const comparable=!!previous&&current.known&&previous.known&&current.total!==null&&previous.total!==null;
 const delta=comparable?current.total-previous.total:null;
 const percent=comparable&&previous.total!==0?delta/Math.abs(previous.total)*100:null;
 return{...current,previous,delta,percent,comparable};
}
/** All three figures come from the same bounded snapshot as the chart. */
export function weeklyDaySummary(raw,date){
 const views=Object.fromEntries(metricKeys.map(key=>[key,weeklyMetricData(raw,key)]));
 const row=views.valid_kills.days.find(row=>row.date===date);
 if(!row||row.future)return null;
 const cells=metricKeys.map(key=>{const day=views[key].days.find(row=>row.date===date);return{key,value:day.value,known:day.metricKnown}});
 const since=typeof row.since==='string'?row.since:null,until=typeof row.until==='string'?row.until:null;
 const zoned=value=>value&&/(?:Z|[+-]\d{2}:\d{2})$/.test(value)&&Number.isFinite(Date.parse(value));
 const hasRange=!!(zoned(since)&&zoned(until)&&Date.parse(since)<Date.parse(until)&&Date.parse(until)-Date.parse(since)<=26*3600000);
 let cutoff='';if(row.today&&hasRange){try{cutoff=new Intl.DateTimeFormat('pt-BR',{timeZone:raw.timezone,hour:'2-digit',minute:'2-digit'}).format(new Date(until))}catch{}}
 return{date,dateLabel:row.dateLabel,label:row.label,today:row.today,hunts:row.hunts,cells,since:hasRange?since:null,until:hasRange?until:null,cutoff};
}
