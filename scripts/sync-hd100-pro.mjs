import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import {assetExtension,mapMedia,validSnapshot} from './static-assets.mjs';
const base='https://django.morgillo.pe';
const data=await (await fetch(base+'/api/content/')).json();
if(!validSnapshot(data))throw Error('Invalid CMS snapshot');
const previous=JSON.parse(await fs.readFile('.static/content.json','utf8'));
const manifest=JSON.parse(await fs.readFile('.static/manifest.json','utf8'));
const sources={
 '63d8e21b-23e0-4781-9473-85ec53dae8c4':'D:/Trabajos_bryan/diseños morgillo flyer A4-páginas/Retroexcavadora HD100 PRO Bull - Conf. 2026.pdf',
 'd6e678f3-e6f7-418c-a7ab-f6f4e01d734d':'output/pdf/hd100-pro/bull-hd100-pro-2026.jpg',
};
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
for(const [id,source] of Object.entries(sources)){
 const response=await fetch(`${base}/api/media/${id}/`);
 if(!response.ok)throw Error('Media response '+response.status);
 const bytes=Buffer.from(await response.arrayBuffer());
 if(hash(bytes)!==hash(await fs.readFile(source)))throw Error('Source mismatch '+id);
 const ext=assetExtension(bytes,response.headers.get('content-type')||'');
 const target=`/cms-assets/${id}.${ext}`;
 await fs.writeFile('public'+target,bytes);
 const entry={id,path:target,bytes:bytes.length,sha256:hash(bytes)};
 const index=manifest.files.findIndex(f=>f.id===id);
 if(index<0)manifest.files.push(entry);else manifest.files[index]=entry;
}
const mapped=mapMedia(data,Object.fromEntries(manifest.files.map(f=>[f.id,f.path])));
for(const old of previous.products.filter(p=>p.id!=='3'&&p.id!=='164')){
 if(JSON.stringify(old)!==JSON.stringify(mapped.products.find(p=>p.id===old.id)))throw Error('Unrelated product changed '+old.id);
}
if(mapped.products.some(p=>p.id==='3')||!mapped.products.some(p=>p.id==='164'&&p.specifications.length===7))throw Error('Incorrect model state');
previous.products=mapped.products;
previous.articles=mapped.articles;
await fs.writeFile('.static/content.json',JSON.stringify(previous));
manifest.generatedAt=new Date().toISOString();
await fs.writeFile('.static/manifest.json',JSON.stringify(manifest,null,2));
console.log(JSON.stringify({products:previous.products.length,articles:previous.articles.length,newAssets:Object.keys(sources),unrelatedProductsUnchanged:true}));
