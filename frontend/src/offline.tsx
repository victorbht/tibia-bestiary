import {StaminaAlarmProvider} from './StaminaAlarm';
import ReconnectButton from './ReconnectButton';
import {useState} from 'react';
import {createRoot} from 'react-dom/client';
import {BatteryCharging,Calculator,ShieldCheck,WifiOff} from 'lucide-react';
import {ThemeControl,ThemeProvider} from './Theme';
import PartyShare from './PartyShare';
import StaminaCalculator from './StaminaCalculator';
import './styles.css';
function OfflineTools(){
 const[tab,setTab]=useState<'share'|'stamina'>('share');
 return <main className="offline-tools"><header><a className="offline-brand" href="/"><ShieldCheck size={27}/>Tibia Tracker</a><ThemeControl/></header><section className="home-card"><p className="eyebrow"><WifiOff size={16}/> Sempre à mão</p><h1>Suas ferramentas, mesmo sem conexão.</h1><p className="home-support">Exp share e stamina funcionam neste dispositivo sem internet. Para acessar personagens, registrar hunts e usar a comunidade, conecte-se ao tracker.</p><ReconnectButton/></section><nav className="online-segments" aria-label="Ferramentas sem conexão"><button type="button" aria-pressed={tab==='share'} onClick={()=>setTab('share')}><Calculator size={17}/> Exp share</button><button type="button" aria-pressed={tab==='stamina'} onClick={()=>setTab('stamina')}><BatteryCharging size={17}/> Stamina</button></nav><section className="home-card" aria-label={tab==='share'?'Exp share':'Stamina'}>{tab==='share'?<PartyShare/>:<StaminaCalculator/>}</section><p className="home-support">Os cálculos são locais. Dados de personagens e hunts não ficam disponíveis nesta tela.</p></main>;
}
createRoot(document.getElementById('root')!).render(<ThemeProvider><StaminaAlarmProvider><OfflineTools/></StaminaAlarmProvider></ThemeProvider>);
