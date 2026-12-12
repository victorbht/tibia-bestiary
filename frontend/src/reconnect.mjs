// Probe the server directly; navigator.onLine can remain stale after reconnection.
export async function serverReachable(signal,fetcher=fetch){
 try{const response=await fetcher(`/health?reconnect=${Date.now()}`,{cache:'no-store',signal});return response.ok&&(await response.json()).status==='ok'}catch{return false}
}
