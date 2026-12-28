import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';
import { existsSync, renameSync } from 'node:fs';
import crypto from 'node:crypto';
import { prepareStatic } from './prepare-static.mjs';
import { writeSeoRedirects } from './seo-redirects.mjs';
import { writeSegmentAliases } from './static-segment-aliases.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const require = createRequire(import.meta.url);
const dynamicRoutes = [
  ['app/maquinaria/[slug]/page.tsx', data=>data.products.length+data.categories.length],
  ['app/marcas/[slug]/page.tsx', data=>data.brands.length],
  ['app/servicios/[slug]/page.tsx', data=>data.services.length],
  ['app/novedades/[slug]/page.tsx', data=>data.articles.filter(item=>item.published).length],
  ['app/eventos/[slug]/page.tsx', data=>data.events.filter(item=>item.published).length],
];
const moved=[];
function restore() {
  for(const [source,disabled] of moved.splice(0).reverse()) if(existsSync(disabled)&&!existsSync(source))renameSync(disabled,source);
}
for(const signal of ['SIGINT','SIGTERM'])process.once(signal,()=>{restore();process.exit(130);});

async function run() {
  // Recover the source if a previous build was forcibly interrupted.
  for(const [relative] of dynamicRoutes){
    const source=path.join(root,relative),disabled=source+'.static-build-disabled';
    if(existsSync(disabled)){
      if(existsSync(source))throw new Error('Hay dos copias de una ruta deshabilitada. Revisar antes de compilar.');
      renameSync(disabled,source);
    }
  }
  let snapshot;
  if(process.argv.includes('--use-prepared')){
    snapshot=JSON.parse(await fs.readFile(path.join(root,'.static/content.json'),'utf8'));
    const manifest=JSON.parse(await fs.readFile(path.join(root,'.static/manifest.json'),'utf8'));
    for(const file of manifest.files){
      const bytes=await fs.readFile(path.join(root,'public',file.path));
      if(crypto.createHash('sha256').update(bytes).digest('hex')!==file.sha256)throw new Error('Los medios preparados cambiaron. Ejecutar una generación completa.');
    }
    console.log('Revisión de código con la copia pública ya preparada; no se actualiza el CMS.');
  }else ({snapshot}=await prepareStatic());
  // Next export rejects [] from generateStaticParams. Omit only empty detail routes.
  // Restore every source file even when compilation fails; never invent placeholder articles.
  for(const [relative,count] of dynamicRoutes){
    if(count(snapshot)===0){
      const source=path.join(root,relative),disabled=source+'.static-build-disabled';
      await fs.rename(source,disabled);moved.push([source,disabled]);
      console.log(`Sin contenido publicado: ${relative} (se conserva la página de listado).`);
    }
  }
  let result;
  try{result = await new Promise((resolve,reject) => {
    const child = spawn(process.execPath, [require.resolve('next/dist/bin/next'), 'build'], {
      cwd:root, stdio:'inherit', env:{...process.env,MORGILLO_STATIC_EXPORT:'1',NEXT_PUBLIC_STATIC_EXPORT:'true'},
    });
    child.on('error',reject);child.on('exit',code=>resolve(code ?? 1));
  });}finally{restore();}
  if (result) throw new Error(`La compilación estática terminó con código ${result}.`);
  await writeSegmentAliases(path.join(root, 'out'));
  // GitHub Pages and ordinary file servers must preserve Next's _next directory.
  await fs.writeFile(path.join(root,'out/.nojekyll'),'');
  await injectLiveRefresh(path.join(root,'out'));
  await injectSiteExtras(path.join(root,'out'));
  await writeSeoRedirects(root, snapshot);
  // The old unused duplicate is kept in source, but is not needed in the published website.
  await fs.rm(path.join(root,'out/models/kubota.glb'),{force:true});
  console.log('Exportación terminada: publicar el contenido de out/. No requiere Node.js en el hosting.');
}

async function injectLiveRefresh(directory) {
  const tag = '<script src="/morgillo-live-refresh.js"></script>';
  const files = await fs.readdir(directory, { recursive: true });
  for (const relative of files) {
    if (!String(relative).endsWith('.html')) continue;
    const file = path.join(directory, String(relative));
    const html = await fs.readFile(file, 'utf8');
    if (html.includes('/morgillo-live-refresh.js') || !html.includes('<head>')) continue;
    const confirmation = String(relative).replaceAll('\\', '/') === 'cotizacion-enviada/index.html';
    const guard = confirmation ? '<script src="/morgillo-quote-confirmation.js"></script>' : '';
    await fs.writeFile(file, html.replace('<head>', `<head>${guard}${tag}`));
  }
}
// Google Analytics, estilos de redes sociales/pie y flechas: antes se agregaban a mano en la web publicada.
const SITE_HEAD = `<script async src="https://www.googletagmanager.com/gtag/js?id=G-NDVPKNY5RF"></script>
<script>
window.dataLayer = window.dataLayer || [];
function gtag(){dataLayer.push(arguments);}
gtag('js', new Date());
gtag('config', 'G-NDVPKNY5RF');
</script><link rel="stylesheet" href="/morgillo-social.css?v=3"/><link rel="stylesheet" href="/morgillo-footer.css?v=2"/>`;
const SITE_BODY = '<script defer src="/morgillo-arrows.js?v=1"></script>';

async function injectSiteExtras(directory) {
  const files = await fs.readdir(directory, { recursive: true });
  for (const relative of files) {
    if (!String(relative).endsWith('.html')) continue;
    const file = path.join(directory, String(relative));
    let html = await fs.readFile(file, 'utf8');
    const confirmation = String(relative).replaceAll('\\', '/') === 'cotizacion-enviada/index.html';
    const head = confirmation ? SITE_HEAD.replace("gtag('config', 'G-NDVPKNY5RF');", "gtag('config', 'G-NDVPKNY5RF', {send_page_view: document.documentElement.dataset.quoteConfirmed === 'true'});") : SITE_HEAD;
    if (!html.includes('googletagmanager.com/gtag/js?id=G-NDVPKNY5RF') && html.includes('</head>')) html = html.replace('</head>', `${head}</head>`);
    if (!html.includes('/morgillo-arrows.js') && html.includes('</body>')) html = html.replace('</body>', `${SITE_BODY}</body>`);
    await fs.writeFile(file, html);
  }
}
run().catch(error=>{console.error(error.message);process.exitCode=1;});
