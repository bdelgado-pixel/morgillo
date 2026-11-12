import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const destination=path.resolve(process.argv[2] || path.join(root,'deployment-packages',new Date().toISOString().replace(/[:.]/g,'-')));
try { await fs.access(destination); throw new Error('La carpeta de entrega ya existe. Elegir una nueva para conservar el respaldo.'); }
catch(error){ if(error.code!=='ENOENT')throw error; }
await fs.access(path.join(root,'out/index.html'));
await fs.mkdir(destination,{recursive:true});
const frontend=path.join(destination,'frontend'),source=path.join(destination,'frontend-source'),backend=path.join(destination,'backend');
const hasBackend=await fs.stat(path.join(root,'backend')).then(stat=>stat.isDirectory()).catch(()=>false);
await fs.cp(path.join(root,'out'),frontend,{recursive:true});
await fs.mkdir(source,{recursive:true});if(hasBackend)await fs.mkdir(backend,{recursive:true});
const blocked=new Set(['node_modules','.next','.static','.git','.venv','venv','__pycache__','backups','media','staticfiles','content-snapshots','cms-assets']);
const filter=file=>{
  const name=path.basename(file);
  if(blocked.has(name)||name.endsWith('.pyc')||name.endsWith('.sqlite3')||name.endsWith('.tsbuildinfo')||name.endsWith('.static-build-disabled'))return false;
  if(name.startsWith('.env')&&!['.env.example','.env.production.example'].includes(name))return false;
  return name!=='morgillo-config.json';
};
for(const directory of ['app','components','data','lib','public','scripts','tests','types','server-only','docs']){
  await fs.cp(path.join(root,directory),path.join(source,directory),{recursive:true,filter});
}
for(const name of ['package.json','package-lock.json','next.config.ts','next-env.d.ts','tsconfig.json','eslint.config.mjs','postcss.config.mjs','.gitignore','.env.example','AGENTS.md','STATIC-HOSTING.md'])await fs.copyFile(path.join(root,name),path.join(source,name));
await fs.copyFile(path.join(root,'STATIC-HOSTING.md'),path.join(frontend,'HOSTING.md'));
await fs.writeFile(path.join(frontend,'README.md'),'# Morgillo — sitio estático\n\nPublicar el contenido de esta rama main directamente en la raíz del dominio. No necesita Node.js.\n\nEl código editable está en la rama source de este mismo repositorio. Ver HOSTING.md para regenerar y publicar out y configurar las campañas.\n');
await fs.writeFile(path.join(source,'README.md'),'# Morgillo — código fuente del frontend\n\nVer STATIC-HOSTING.md. Ejecutar npm ci y npm run build con Django disponible para generar out. La rama main contiene la web ya generada.\n');
if(hasBackend){
  for(const directory of ['config','content','static','templates'])await fs.cp(path.join(root,'backend',directory),path.join(backend,directory),{recursive:true,filter});
  for(const name of ['manage.py','requirements.txt','passenger_wsgi.py','.gitignore','.env.example','.env.production.example','HOSTING.md','POSTGRESQL.md','setup_local.py','seed-data.json'])await fs.copyFile(path.join(root,'backend',name),path.join(backend,name));
  await fs.mkdir(path.join(backend,'docs'),{recursive:true});
  await fs.copyFile(path.join(root,'docs/SEDES-ADMINISTRABLES.md'),path.join(backend,'docs/SEDES-ADMINISTRABLES.md'));
  await fs.writeFile(path.join(backend,'README.md'),'# Morgillo — backend Django\n\nLa aplicación está en la raíz de este repositorio. Ver HOSTING.md para cPanel/Passenger o Gunicorn. La base de datos, las credenciales y los respaldos deben configurarse fuera de Git.\n');
}
async function inspect(directory){
  let count=0,bytes=0;
  for(const entry of await fs.readdir(directory,{withFileTypes:true})){
    const file=path.join(directory,entry.name);
    if(entry.isDirectory()){
      if(blocked.has(entry.name))throw new Error(`Carpeta privada o generada en la entrega: ${entry.name}`);
      const child=await inspect(file);count+=child.count;bytes+=child.bytes;
    }else{
      if(entry.name.startsWith('.env')&&!['.env.example','.env.production.example'].includes(entry.name))throw new Error('Una entrega contiene un archivo privado de configuración.');
      if(entry.name.endsWith('.sqlite3')||entry.name.endsWith('.pyc'))throw new Error('Una entrega contiene datos locales.');
      const stat=await fs.stat(file);
      if(stat.size>=100*1024*1024)throw new Error(`Archivo demasiado grande para GitHub: ${entry.name}`);
      count++;bytes+=stat.size;
    }
  }
  return {count,bytes};
}
// Generated public CMS assets are expected in the compiled frontend, not in source/backend.
const manifest={generatedAt:new Date().toISOString(),frontend:{path:frontend},source:{path:source,...await inspect(source)},backend:hasBackend?{path:backend,...await inspect(backend)}:null};
await fs.writeFile(path.join(destination,'delivery.json'),JSON.stringify(manifest,null,2));
console.log(JSON.stringify(manifest,null,2));
