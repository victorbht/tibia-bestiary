export type LevelSync = {
  character_id:number; name:string; level:number;
  status:'updated'|'unchanged'|'cached'|'busy'|'failed'|'conflict';
  checked_at:string|null; attempted_at:string|null; retry_at:string|null; message:string|null;
};
export type LevelApi = (path:string,options?:RequestInit)=>Promise<any>;
const requests = new Map<number,Promise<LevelSync>>();
export const levelSyncEvent = 'tracker:level-synced';

export function syncCharacterLevel(api:LevelApi,id:number,force=false):Promise<LevelSync> {
  const existing=requests.get(id);
  if(existing)return existing;
  const request=api(`/characters/${id}/level-sync${force?'?force=true':''}`,{method:'POST'})
    .then((value:LevelSync)=>{
      window.dispatchEvent(new CustomEvent<LevelSync>(levelSyncEvent,{detail:value}));
      return value;
    }).finally(()=>{requests.delete(id)});
  requests.set(id,request);
  return request;
}
