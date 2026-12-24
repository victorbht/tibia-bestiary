export class ApiError extends Error {
 constructor(message,status=0){super(message);this.name='ApiError';this.status=status}
}
const retryStatuses=new Set([502,503,504]);
export async function requestJson(url,options={},config={}){
 const fetcher=config.fetcher??globalThis.fetch,timeoutMs=config.timeoutMs??20000,delay=config.retryDelayMs??400;
 const controller=new AbortController(),external=options.signal,readOnly=['GET','HEAD'].includes((options.method??'GET').toUpperCase());
 let timedOut=false;const abort=()=>controller.abort(external?.reason);
 if(external?.aborted)abort();else external?.addEventListener('abort',abort,{once:true});
 const timer=setTimeout(()=>{timedOut=true;controller.abort()},timeoutMs);
 try{
  for(let attempt=0;;attempt++){
   let response;
   try{response=await fetcher(url,{...options,signal:controller.signal})}
   catch(error){
    if(external?.aborted)throw error;
    if(timedOut)throw new ApiError(readOnly?'O servidor demorou para responder. Tente carregar esta área novamente.':'A confirmação demorou. Confira o histórico antes de enviar novamente.');
    if(readOnly&&attempt===0&&!controller.signal.aborted){await pause(delay,controller.signal);continue}
    throw new ApiError(readOnly?'Não foi possível conectar ao servidor. Tente novamente.':'Não foi possível confirmar o envio. Confira o histórico antes de enviar novamente.');
   }
   if(readOnly&&attempt===0&&retryStatuses.has(response.status)){await pause(delay,controller.signal);continue}
   if(!response.ok){let detail=response.status>=500?(readOnly?'O serviço está indisponível no momento. Tente novamente em instantes.':'O servidor não confirmou a operação. Confira o histórico antes de tentar novamente.'):`HTTP ${response.status}`;try{const body=await response.json();if(typeof body.detail==='string')detail=body.detail}catch{}throw new ApiError(detail,response.status)}
   if(response.status===204||options.method?.toUpperCase()==='HEAD')return null;
   try{return await response.json()}catch{throw new ApiError(readOnly?'A resposta do servidor não pôde ser lida. Tente carregar esta área novamente.':'A resposta não pôde ser confirmada. Confira o histórico antes de enviar novamente.',response.status)}
  }
 }catch(error){if(timedOut&&!external?.aborted&&!(error instanceof ApiError))throw new ApiError(readOnly?'O servidor demorou para responder. Tente carregar esta área novamente.':'A confirmação demorou. Confira o histórico antes de enviar novamente.');throw error}finally{clearTimeout(timer);external?.removeEventListener('abort',abort)}
}
function pause(ms,signal){return new Promise((resolve,reject)=>{const abort=()=>{clearTimeout(timer);reject(signal.reason??new DOMException('Cancelado','AbortError'))};const timer=setTimeout(()=>{signal.removeEventListener('abort',abort);resolve()},ms);if(signal.aborted)abort();else signal.addEventListener('abort',abort,{once:true})})}
