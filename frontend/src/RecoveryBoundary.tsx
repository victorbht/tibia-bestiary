import {Component,type ErrorInfo,type ReactNode} from 'react';
import {AlertCircle,RefreshCw} from 'lucide-react';
import './recoveryBoundary.css';
export default class RecoveryBoundary extends Component<{children:ReactNode;resetKey?:string},{failed:boolean;attempt:number}>{
 state={failed:false,attempt:0};
 static getDerivedStateFromError(){return{failed:true}}
 componentDidCatch(_error:Error,_info:ErrorInfo){/* No form values, tokens or private player data are sent. */}
 componentDidUpdate(previous:{resetKey?:string}){if(previous.resetKey!==this.props.resetKey&&this.state.failed)this.setState({failed:false})}
 render(){if(this.state.failed)return <section className="recovery-boundary" role="alert"><AlertCircle size={32}/><div><h3>Esta área não pôde ser exibida</h3><p>Os dados já salvos permanecem na sua conta. Você pode tentar abrir novamente ou usar outro menu.</p><button type="button" onClick={()=>this.setState(s=>({failed:false,attempt:s.attempt+1}))}><RefreshCw size={16}/> Tentar abrir novamente</button><button className="secondary" type="button" onClick={()=>window.location.reload()}>Recarregar página</button></div></section>;return <div key={this.state.attempt} className="recovery-content">{this.props.children}</div>}
}
