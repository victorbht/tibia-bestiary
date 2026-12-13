type Worker={recognize:(image:string)=>Promise<{data:{text:string;confidence:number}}>;setParameters:(p:Record<string,string>)=>Promise<unknown>;terminate:()=>Promise<unknown>};
type Engine={createWorker:(lang:string,oem:number,options:Record<string,unknown>)=>Promise<Worker>};
declare global{interface Window{Tesseract?:Engine}}
let script:Promise<Engine>|null=null;
export async function createLocalReader(progress:(message:string)=>void):Promise<Worker>{
 if(!script)script=new Promise((resolve,reject)=>{
  if(window.Tesseract){resolve(window.Tesseract);return}
  const tag=document.createElement('script');tag.src='/hunt-ocr/tesseract.min.js';
  tag.onload=()=>window.Tesseract?resolve(window.Tesseract):reject(Error('Leitor indisponível.'));
  tag.onerror=()=>{tag.remove();script=null;reject(Error('Não foi possível carregar o leitor local. Atualize a página.'))};document.head.append(tag);
 });
 const engine=await script;
 const worker=await engine.createWorker('eng',1,{workerPath:'/hunt-ocr/worker.min.js',corePath:'/hunt-ocr/core',langPath:'/hunt-ocr/lang',workerBlobURL:false,logger:(m:{status?:string;progress?:number})=>progress(m.status==='recognizing text'?'Lendo áreas selecionadas…':'Preparando leitor local…')});
 try{await worker.setParameters({preserve_interword_spaces:'1',user_defined_dpi:'150',tessedit_pageseg_mode:'6'})}catch(error){await worker.terminate();throw error}
 return worker;
}
