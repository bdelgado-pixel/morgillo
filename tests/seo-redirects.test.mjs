import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { register } from 'node:module';
import { resolveSeoRedirects } from '../scripts/seo-redirects.mjs';

register(new URL('./ts-ext-hook.mjs', import.meta.url));
const { legacyProductSlugs } = await import('../lib/product-display.ts');

test('all existing product aliases have one HTTP redirect to the same canonical product', () => {
  const rules = JSON.parse(readFileSync(new URL('../data/legacy-seo-redirects.json', import.meta.url)));
  const aliases = rules.filter(rule => rule.from.startsWith('/maquinaria/demo-'));
  assert.equal(aliases.length, Object.keys(legacyProductSlugs).length);
  const resolved = resolveSeoRedirects(aliases, {});
  for (const [legacy, canonical] of Object.entries(legacyProductSlugs)) {
    const matches = resolved.filter(rule => new RegExp(rule.pattern).test(`maquinaria/${legacy}/`));
    assert.equal(matches.length, 1);
    assert.equal(matches[0].to, `/maquinaria/${canonical}/`);
    assert.equal(resolved.some(rule => new RegExp(rule.pattern).test(matches[0].to.slice(1))), false);
  }
});

test('PDF redirects follow the current published CMS document', () => {
  const rules = [{ from: '/wp-content/uploads/2026/04/M108S.pdf', pdfProductId: '1' }];
  const product = { id: '1', published: true, mock: false, documents: [{ kind: 'pdf', url: '/cms-assets/current.pdf' }] };
  assert.equal(resolveSeoRedirects(rules, { products: [product] })[0].to, '/cms-assets/current.pdf');
  assert.throws(() => resolveSeoRedirects(rules, { products: [{ ...product, published: false }] }));
  assert.throws(() => resolveSeoRedirects(rules, { products: [{ ...product, documents: [] }] }));
});

test('legacy rules match exact paths, with optional trailing slash and literal dots', () => {
  const [rule] = resolveSeoRedirects([{ from: '/old/M108S.pdf', to: '/cms-assets/current.pdf' }], {});
  const pattern = new RegExp(rule.pattern);
  assert.ok(pattern.test('old/M108S.pdf'));
  assert.ok(pattern.test('old/M108S.pdf/'));
  for (const value of ['old/M108Sxpdf', 'other/old/M108S.pdf', 'old/M108S.pdf/extra']) assert.ok(!pattern.test(value));
  for (const to of ['//evil.example/path', '/../../private', 'https://evil.example', '/bad\nHeader']) {
    assert.throws(() => resolveSeoRedirects([{ from: '/old/', to }], {}));
  }
});

test('all 50 Search Console URLs have a decision; removed models and template content remain 404', () => {
  const audit = JSON.parse(readFileSync(new URL('../docs/seo/search-console-404-2026-12-14.json', import.meta.url)));
  assert.equal(audit.urls.length, 50);
  assert.equal(audit.urls.filter(item => item.action === 'redirect301').length, 24);
  for (const suffix of ['listings/sk28sr/', 'listings/sk55srx/', 'listings/bull-hd-76-4wd/', 'auto-loan-calculator/', 'wp-*.php']) {
    assert.equal(audit.urls.find(item => item.url === `https://morgillo.pe/${suffix}`).action, 'keep404');
  }
});
