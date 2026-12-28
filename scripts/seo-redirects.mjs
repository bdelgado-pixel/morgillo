import fs from 'node:fs/promises';
import path from 'node:path';

const escapePattern = value => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

export function resolveSeoRedirects(rules, snapshot) {
  return rules.map(rule => {
    let to = rule.to;
    if (rule.pdfProductId) {
      const product = snapshot.products.find(item => item.id === rule.pdfProductId && item.published && !item.mock);
      const documents = product?.documents.filter(doc => doc.kind === 'pdf') || [];
      if (documents.length !== 1) throw new Error(`Revisar la ficha PDF del CMS para ${rule.from}.`);
      to = documents[0].url;
    }
    // These are exact legacy paths, never wildcard rules or external destinations.
    for (const value of [rule.from, to]) {
      if (typeof value !== 'string' || !/^\/(?!\/)[\w/?.=&-]*$/.test(value) || value.includes('..')) {
        throw new Error(`Redirección SEO inválida: ${rule.from}`);
      }
    }
    if (rule.from === to || rule.from.includes('?')) throw new Error(`Origen SEO inválido: ${rule.from}`);
    const pattern = '^' + escapePattern(rule.from.replace(/^\//, '').replace(/\/$/, '')) + '/?$';
    return { ...rule, to, pattern };
  });
}

export async function writeSeoRedirects(root, snapshot) {
  const rules = JSON.parse(await fs.readFile(path.join(root, 'data/legacy-seo-redirects.json'), 'utf8'));
  const redirects = resolveSeoRedirects(rules, snapshot);
  for (const rule of redirects) {
    const pathname = new URL(rule.to, 'https://example.com').pathname;
    const relative = pathname.replace(/^\//, '');
    const target = pathname.endsWith('/') ? path.join(relative, 'index.html') : relative;
    await fs.access(path.join(root, 'out', target));
  }
  const block = [
    '# SEO: rutas revisadas en Search Console el 2026-12-14.',
    '# Los PDF se resuelven desde el CMS; no editar URLs de medios a mano.',
    '<IfModule mod_rewrite.c>',
    '  RewriteEngine On',
    ...redirects.map(rule => `  RewriteRule ${rule.pattern} ${rule.to} [R=301,L,NE]`),
    '</IfModule>',
    '',
  ].join('\n');
  const original = await fs.readFile(path.join(root, 'public/.htaccess'), 'utf8');
  await fs.writeFile(path.join(root, 'out/.htaccess'), original + '\n' + block);
  console.log(`SEO: ${redirects.length} redirecciones adicionales con destinos exportados verificados.`);
}
