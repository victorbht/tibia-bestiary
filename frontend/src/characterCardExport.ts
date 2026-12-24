const embedded=new Map<string,Promise<string>>();
async function imageDataUrl(href:string){
 if(href.startsWith('data:image/'))return href;
 const url=new URL(href,window.location.href);
 if(url.origin!==window.location.origin)throw Error('O recurso do card não pertence a este aplicativo.');
 let pending=embedded.get(url.href);
 if(!pending){pending=(async()=>{const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),15000);try{const response=await fetch(url.href,{signal:controller.signal,credentials:'same-origin'});if(!response.ok)throw Error('Não foi possível carregar a arte do card.');const blob=await response.blob();if(!blob.type.startsWith('image/'))throw Error('A arte do card não está disponível.');return await new Promise<string>((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result));reader.onerror=()=>reject(Error('Não foi possível preparar a arte.'));reader.readAsDataURL(blob)})}finally{clearTimeout(timer)}})();embedded.set(url.href,pending);pending.catch(()=>embedded.delete(url.href))}
 return pending;
}
export async function characterCardPng(svg: SVGSVGElement): Promise<Blob> {
 // Only images actually present in this card are embedded, leaving JS chunks small.
 const copy=svg.cloneNode(true)as SVGSVGElement;
 await Promise.all(Array.from(copy.querySelectorAll('image')).map(async image=>{const href=image.getAttribute('href');if(href)image.setAttribute('href',await imageDataUrl(href))}));
 const source=new XMLSerializer().serializeToString(copy),url=URL.createObjectURL(new Blob([source],{type:'image/svg+xml;charset=utf-8'}));
 try {
  const image=new Image();
  await new Promise<void>((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('A geração do card demorou. Tente novamente.')),15000);image.onload=()=>{clearTimeout(timer);resolve()};image.onerror=()=>{clearTimeout(timer);reject(Error('Não foi possível preparar a imagem.'))};image.src=url;});
  const canvas=document.createElement('canvas');canvas.width=1200;canvas.height=800;
  const context=canvas.getContext('2d');if(!context)throw Error('Seu navegador não conseguiu criar a imagem.');
  context.drawImage(image,0,0,canvas.width,canvas.height);
  return await new Promise<Blob>((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(Error('Não foi possível gerar o PNG.')),'image/png'));
 } finally {URL.revokeObjectURL(url);}
}
