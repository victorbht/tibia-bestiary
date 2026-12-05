import {useEffect,useState} from 'react';
import {Eye,Palette,Settings,ShieldCheck} from 'lucide-react';
import {ThemeControl} from './Theme';
import CreatureLoading from './CreatureLoading';
import DeleteAccount from './DeleteAccount';
import {InstallAppCard} from './Pwa';
type Character={id:number;name:string;guild_public:boolean;badges_public:boolean};
type Request=<T>(path:string,options?:RequestInit)=>Promise<T>;
export default function Preferences({online,request}:{online:boolean;request:Request}){
 const[characters,setCharacters]=useState<Character[]>([]),[loading,setLoading]=useState(online),[saving,setSaving]=useState<number|null>(null),[error,setError]=useState(''),[notice,setNotice]=useState(''),[revision,setRevision]=useState(0);
 useEffect(()=>{if(!online)return;let stopped=false;setLoading(true);setError('');void request<Character[]>('/characters').then(rows=>{if(!stopped)setCharacters(rows)}).catch(err=>{if(!stopped)setError(err instanceof Error?err.message:'Não foi possível carregar suas preferências.')}).finally(()=>{if(!stopped)setLoading(false)});return()=>{stopped=true}},[online,request,revision]);
 async function change(character:Character,field:'guild_public'|'badges_public',value:boolean){
  if(saving!==null)return;setSaving(character.id);setError('');setNotice('');
  try{await request(`/online/characters/${character.id}/${field==='guild_public'?'visibility':'badges-visibility'}`,{method:'PATCH',body:JSON.stringify({public:value})});setCharacters(rows=>rows.map(row=>row.id===character.id?{...row,[field]:value,...(field==='guild_public'&&!value?{badges_public:false}:{})}:row));setNotice(`Preferência de ${character.name} salva.`)}catch(err){setError(err instanceof Error?err.message:'Não foi possível salvar a preferência.')}finally{setSaving(null)}
 }
 return <section className="preferences-page" aria-label="Configurações"><div className="section-page-heading"><div><p className="eyebrow">Do seu jeito</p><h3><Settings size={22}/> Configurações</h3><p className="home-support">As alterações são salvas automaticamente.</p></div></div>
  <section className="home-card preference-card"><h4><Palette size={19}/> Aparência</h4><p className="home-support">Escolha o tema para este dispositivo ou acompanhe a configuração do sistema.</p><ThemeControl/></section>
  <InstallAppCard/>
  <section className="home-card preference-card"><h4><ShieldCheck size={19}/> Privacidade</h4>{online?<><p className="home-support">Novos personagens são públicos por padrão. Você pode torná-los privados abaixo. As preferências anteriores são mantidas. A visibilidade é salva na sua conta, por personagem. Personagens privados não aparecem nos perfis e rankings da comunidade e não podem ser usados em comparativos. Os dois personagens precisam estar públicos para comparar. Desativar o perfil público também oculta suas badges.</p>{loading&&<CreatureLoading label="Carregando privacidade…"/>}{error&&<p role="alert" className="form-error">{error}<button className="small-button" disabled={saving!==null} onClick={()=>setRevision(v=>v+1)}>Recarregar</button></p>}{notice&&<p role="status" className="form-success">{notice}</p>}{!loading&&characters.map(character=><article className="preference-character" key={character.id}><strong>{character.name}</strong><label><input type="checkbox" checked={!!character.guild_public} disabled={saving!==null} onChange={event=>void change(character,'guild_public',event.target.checked)}/><Eye size={16}/> Perfil público</label><label><input type="checkbox" checked={!!character.badges_public} disabled={saving!==null||!character.guild_public} onChange={event=>void change(character,'badges_public',event.target.checked)}/> Exibir badges no perfil público</label>{saving===character.id&&<CreatureLoading compact label="Salvando privacidade…"/>}</article>)}{!loading&&!error&&!characters.length&&<p className="home-support">Crie ou importe um personagem para configurar a visibilidade.</p>}</>:<p className="home-support">No modo offline, os dados ficam no seu computador. As opções de compartilhamento aparecem ao acessar o serviço online.</p>}</section>
 {online&&<DeleteAccount request={request}/>}
 </section>;
}
