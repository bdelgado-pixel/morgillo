import { register } from 'node:module';
import test from 'node:test';
import assert from 'node:assert/strict';

register(new URL('./ts-ext-hook.mjs', import.meta.url));
const { organizationData, breadcrumbData, serializeStructuredData } = await import('../lib/structured-data.ts');

test('organization follows CMS settings and omits absent or unsafe data', () => {
  const site = { name: 'Updated company', url: 'https://example.com', logo: '/logo.png', companyDescription: 'CMS description', phone: '123', address: 'CMS address', social: [{ href: 'https://social.example/company' }, { href: 'javascript:alert(1)' }] };
  const result = JSON.parse(serializeStructuredData(organizationData(site)));
  assert.equal(result.name, site.name);
  assert.equal(result.logo, 'https://example.com/logo.png');
  assert.equal(result.address, site.address);
  assert.equal(result.description, site.companyDescription);
  assert.equal(result.telephone, site.phone);
  assert.ok(!('email' in result));
  assert.deepEqual(result.sameAs, ['https://social.example/company']);
});

test('breadcrumbs retain canonical URLs and consecutive positions', () => {
  const items = [{ name: 'Catálogo', path: '/maquinaria/' }, { name: 'Modelo', path: '/maquinaria/modelo/' }];
  const result = breadcrumbData('https://example.com', items);
  assert.deepEqual(result.itemListElement.map(item => item.position), [1, 2]);
  assert.equal(result.itemListElement[1].item, 'https://example.com/maquinaria/modelo/');
});

test('CMS text cannot escape JSON-LD into executable markup', () => {
  const value = { name: '</script><script>alert(1)</script>' };
  const json = serializeStructuredData(value);
  assert.ok(!json.includes('<'));
  assert.deepEqual(JSON.parse(json), value);
});
