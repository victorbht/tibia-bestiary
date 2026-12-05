export async function characterCardPng(svg: SVGSVGElement): Promise<Blob> {
 const source=new XMLSerializer().serializeToString(svg);
 const url=URL.createObjectURL(new Blob([source],{type:'image/svg+xml;charset=utf-8'}));
 try {
  const image=new Image();
  await new Promise<void>((resolve,reject)=>{image.onload=()=>resolve();image.onerror=()=>reject(new Error('Não foi possível preparar a imagem.'));image.src=url;});
  const canvas=document.createElement('canvas');canvas.width=1200;canvas.height=800;
  const context=canvas.getContext('2d');if(!context)throw Error('Seu navegador não conseguiu criar a imagem.');
  context.drawImage(image,0,0,canvas.width,canvas.height);
  return await new Promise<Blob>((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(new Error('Não foi possível gerar o PNG.')),'image/png'));
 } finally {URL.revokeObjectURL(url);}
}
