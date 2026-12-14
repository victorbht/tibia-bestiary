const windowMs=600000;
export function systemQuote(q){return q?.source==='system_capture'||q?.timestamp_precision==='10_minutes'}
export function quoteDateTime(q){const t=Date.parse(q.observed_at);return systemQuote(q)&&Number.isFinite(t)?new Date(Math.floor(t/windowMs)*windowMs).toISOString():q.observed_at}
export function quoteTime(q,now=Date.now()){
 if(!systemQuote(q))return new Date(q.observed_at).toLocaleString('pt-BR');
 const t=Date.parse(quoteDateTime(q));if(!Number.isFinite(t))return 'Horário aproximado indisponível';
 const windows=Math.max(0,Math.floor(now/windowMs)-Math.floor(t/windowMs));
 if(windows===0)return 'Há menos de 10 minutos';
 if(windows<3)return `Há cerca de ${windows*10} minutos`;
 if(windows<6)return 'Há menos de 1 hora';
 if(windows<12)return 'Há cerca de 1 hora';
 if(windows<144)return `Há cerca de ${Math.floor(windows/6)} horas`;
 const days=Math.floor(windows/144);return `Há cerca de ${days} ${days===1?'dia':'dias'}`;
}
export function quoteTimeDetail(q){
 if(!systemQuote(q))return new Date(q.observed_at).toLocaleString('pt-BR');
 const start=new Date(quoteDateTime(q));if(!Number.isFinite(start.getTime()))return 'Horário aproximado indisponível';
 const end=new Date(start.getTime()+windowMs),time=d=>d.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'});
 return `${start.toLocaleDateString('pt-BR')} · ${time(start)}–${end.toDateString()===start.toDateString()?'':end.toLocaleDateString('pt-BR')+' · '}${time(end)} (aprox.)`;
}
