// Pinned same-origin OCR resources. No frame or player data is sent to a provider.
import {readFile,mkdir,writeFile,rename} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
const manifest=JSON.parse(await readFile(new URL('./live_ocr_assets.json',import.meta.url),'utf8'));
const root=new URL('../frontend/public/hunt-ocr/',import.meta.url);
const sha=b=>createHash('sha256').update(b).digest('hex');
for(const asset of manifest.assets){
 const target=new URL(asset.path,root);
 try{if(sha(await readFile(target))===asset.sha256)continue}catch{}
 let bytes;
 for(let attempt=0;attempt<2;attempt++){
  try{const response=await fetch(asset.url,{signal:AbortSignal.timeout(60000)});if(!response.ok)throw Error(`HTTP ${response.status}`);bytes=Buffer.from(await response.arrayBuffer());if(sha(bytes)!==asset.sha256)throw Error('Digest mismatch');break}catch(e){if(attempt)throw e}
 }
 await mkdir(new URL('.',target),{recursive:true});
 const tmp=fileURLToPath(target)+'.tmp';await writeFile(tmp,bytes);await rename(tmp,fileURLToPath(target));
}
console.log(`Local OCR ready: ${manifest.assets.length} verified resources`);
