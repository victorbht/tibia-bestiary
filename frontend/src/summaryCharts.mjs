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
