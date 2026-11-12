// Local preview only. The production hosting serves out/ directly without Node.js.
import http from 'node:http';
import fs from 'node:fs/promises';
import { createReadStream } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../out');
const port=Number(process.env.PORT || 3000);
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8','.txt':'text/plain; charset=utf-8','.xml':'application/xml; charset=utf-8','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.ico':'image/x-icon','.pdf':'application/pdf','.glb':'model/gltf-binary','.woff2':'font/woff2','.ttf':'font/ttf','.mp4':'video/mp4','.vtt':'text/vtt; charset=utf-8'};
await fs.access(path.join(root,'index.html'));
http.createServer(async(req,res)=>{
  if(!['GET','HEAD'].includes(req.method)){res.writeHead(405);res.end();return;}
  try{
    const url=new URL(req.url,'http://127.0.0.1');
    const parts=decodeURIComponent(url.pathname).split('/');
    if(parts.some(part=>part.startsWith('.'))){res.writeHead(404);res.end();return;}
    let file=path.resolve(root,'.'+decodeURIComponent(url.pathname));
    if(file!==root&&!file.startsWith(root+path.sep)){res.writeHead(404);res.end();return;}
    let stat;
    try{stat=await fs.stat(file);}catch{stat=null;}
    if(stat?.isDirectory()){
      if(!url.pathname.endsWith('/')){res.writeHead(308,{Location:url.pathname+'/'+url.search});res.end();return;}
      file=path.join(file,'index.html');
      try{stat=await fs.stat(file);}catch{stat=null;}
    }
    let status=200;
    if(!stat?.isFile()){status=404;file=path.join(root,'404.html');stat=await fs.stat(file);}
    const headers={'Content-Type':mime[path.extname(file)]||'application/octet-stream','X-Content-Type-Options':'nosniff','Cache-Control':'no-store','Content-Length':stat.size};
    if(path.extname(file)==='.pdf')headers['Content-Disposition']=`inline; filename="${path.basename(file)}"`;
    let start=0, end=stat.size-1;
    headers['Accept-Ranges']='bytes';
    if(status===200 && req.headers.range){
      const range=/^bytes=(\d*)-(\d*)$/.exec(req.headers.range);
      if(!range || (!range[1]&&!range[2])) {res.writeHead(416,{'Content-Range':`bytes */${stat.size}`});res.end();return;}
      if(range[1]){start=Number(range[1]);end=range[2]?Math.min(Number(range[2]),end):end;}
      else {start=Math.max(0,stat.size-Number(range[2]));}
      if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start>end||start>=stat.size){res.writeHead(416,{'Content-Range':`bytes */${stat.size}`});res.end();return;}
      status=206;headers['Content-Range']=`bytes ${start}-${end}/${stat.size}`;headers['Content-Length']=end-start+1;
    }
    res.writeHead(status,headers);
    if(req.method==='HEAD')res.end();else createReadStream(file,{start,end}).on('error',()=>res.destroy()).pipe(res);
  }catch{res.writeHead(400);res.end('Solicitud inválida');}
}).listen(port,'127.0.0.1',()=>console.log(`Vista estática: http://127.0.0.1:${port} (sin servidor Next.js)`));
