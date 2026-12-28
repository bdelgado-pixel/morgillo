import { register } from 'node:module';
import test from 'node:test';
import assert from 'node:assert/strict';
register(new URL('./ts-ext-hook.mjs', import.meta.url));
const {articleParts} = await import('../lib/article-links.ts');

test('CMS article text links only to the configured origin and preserves punctuation', () => {
  const text = 'Ficha: https://morgillo.pe/maquinaria/kubota-m108s/. Otro https://morgillo.pe/contacto/?sede=tarapoto#sedes';
  const parts = articleParts(text, 'https://morgillo.pe');
  assert.equal(parts.map(p=>p.text).join(''), text);
  assert.deepEqual(parts.filter(p=>p.href).map(p=>p.href), ['/maquinaria/kubota-m108s/', '/contacto/?sede=tarapoto#sedes']);
  const unsafe = 'javascript:alert(1) <img src=x> https://morgillo.pe.evil.test/ https://user@morgillo.pe/ https://external.example/';
  assert.deepEqual(articleParts(unsafe, 'https://morgillo.pe'), [{text:unsafe}]);
});
