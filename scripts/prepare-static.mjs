import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { assetExtension, collectMedia, mapMedia, validSnapshot } from './static-assets.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const require = createRequire(import.meta.url);
require('@next/env').loadEnvConfig(root, false);

function origin(value, label) {
  let url;
  try { url = new URL(value); } catch { throw new Error(`${label} debe ser una dirección HTTP/HTTPS válida.`); }
  if (!['https:','http:'].includes(url.protocol) || url.username || url.password || url.pathname !== '/' || url.search || url.hash) throw new Error(`${label} debe ser solo el origen, sin claves ni rutas.`);
  return url.origin;
}

async function get(url) {
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const response = await fetch(url, { signal: AbortSignal.timeout(60000), redirect:'error' });
      if (!response.ok) throw new Error(`El CMS respondió ${response.status}.`);
      return response;
    } catch (error) { if (attempt === 2) throw error; }
  }
}

// Descarga completa de un archivo (fotos grandes en conexiones lentas): hasta 5 intentos de 4 minutos.
async function download(url) {
  let last;
  for (let attempt = 0; attempt < 5; attempt++) {
    try {
      const response = await fetch(url, { signal: AbortSignal.timeout(240000), redirect:'error' });
      if (!response.ok) throw new Error(`El CMS respondió ${response.status}.`);
      return { bytes: Buffer.from(await response.arrayBuffer()), type: response.headers.get('content-type') || '' };
    } catch (error) {
      last = error;
      console.log(`Reintentando ${url.split('/').slice(-2, -1)[0]} (${attempt + 1}/5)…`);
      await new Promise(resolve => setTimeout(resolve, 2000 * (attempt + 1)));
    }
  }
  throw last;
}

export async function prepareStatic() {
  if (process.env.CONTENT_SOURCE === 'mock') throw new Error('La entrega estática debe usar el contenido real del CMS, no datos de demostración.');
  const cms = origin(process.env.CMS_INTERNAL_URL || 'http://127.0.0.1:8000', 'CMS_INTERNAL_URL');
  const siteUrl = origin(process.env.SITE_URL || 'https://morgillo.pe', 'SITE_URL');
  const backendUrl = process.env.CMS_PUBLIC_URL ? origin(process.env.CMS_PUBLIC_URL, 'CMS_PUBLIC_URL') : '';
  if (backendUrl && !backendUrl.startsWith('https://')) throw new Error('CMS_PUBLIC_URL de producción debe usar HTTPS.');
  const data = await (await get(`${cms}/api/content/`)).json();
  if (!validSnapshot(data)) throw new Error('El CMS devolvió contenido incompleto. La exportación se detuvo.');
  const ids = [...collectMedia(data)];
  const directory = path.join(root, 'public/cms-assets');
  const privateDirectory = path.join(root, '.static');
  await fs.mkdir(directory, { recursive:true });
  await fs.mkdir(privateDirectory, { recursive:true });
  const files = [], replacements = {};
  let position = 0;
  async function worker() {
    while (position < ids.length) {
      const id = ids[position++];
      const { bytes, type } = await download(`${cms}/api/media/${id}/`);
      let extension;
      try { extension = assetExtension(bytes, type); }
      catch { throw new Error(`El archivo público ${id} no es una imagen o PDF válido. Revisa ese archivo en el CMS.`); }
      const name = `${id}.${extension}`;
      await fs.writeFile(path.join(directory, name), bytes);
      replacements[id] = `/cms-assets/${name}`;
      files.push({id,path:replacements[id],bytes:bytes.length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')});
      console.log(`Medios del CMS: ${files.length}/${ids.length}`);
    }
  }
  await Promise.all(Array.from({length:3}, worker));
  const snapshot = mapMedia(data, replacements);
  snapshot.site.url = siteUrl;
  // Build metadata is private to the build directory; the snapshot contains public content only.
  await fs.writeFile(path.join(privateDirectory, 'content.json'), JSON.stringify(snapshot));
  await fs.writeFile(path.join(privateDirectory, 'manifest.json'), JSON.stringify({generatedAt:new Date().toISOString(),siteUrl,files},null,2));
  await fs.writeFile(path.join(root, 'public/morgillo-config.json'), JSON.stringify({backendUrl},null,2)+'\n');
  console.log(`CMS listo: ${snapshot.products.length} equipos y ${files.length} archivos públicos. Dominio: ${siteUrl}`);
  if (!backendUrl) console.log('Campañas en modo copia estática. El proveedor puede activar Django editando morgillo-config.json.');
  return {snapshot,files,siteUrl};
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  prepareStatic().catch(error => { console.error(error.message); process.exitCode=1; });
}
