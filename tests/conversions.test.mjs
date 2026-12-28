import { register } from 'node:module';
import test from 'node:test';
import assert from 'node:assert/strict';

register(new URL('./ts-ext-hook.mjs', import.meta.url));
const { submitQuote } = await import('../lib/quote.ts');
const { trackConversion } = await import('../lib/conversions.ts');

function installGlobal(t, name, value) {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, name);
  Object.defineProperty(globalThis, name, { configurable: true, writable: true, value });
  t.after(() => {
    if (descriptor) Object.defineProperty(globalThis, name, descriptor);
    else delete globalThis[name];
  });
}

test('only confirmed quotes generate a lead, without customer data', async (t) => {
  const calls = [];
  installGlobal(t, 'window', { gtag: (...args) => calls.push(args) });
  installGlobal(t, 'location', { hostname: 'morgillo.pe' });
  installGlobal(t, 'navigator', { doNotTrack: '0' });
  let status = 201;
  t.mock.method(globalThis, 'fetch', async (url) => {
    if (url === '/morgillo-config.json') return { json: async () => ({ backendUrl: 'https://cms.example.com' }) };
    return { status, json: async () => ({ error: 'Rejected' }) };
  });
  const payload = { nombre: 'Private name', celular: '999999999', correo: 'private@example.com', maquina: 'Tractor' };
  assert.equal((await submitQuote(payload)).ok, true);
  assert.deepEqual(calls, [['event', 'generate_lead', { method: 'web_quote', transport_type: 'beacon' }]]);
  for (status of [200, 400, 500]) assert.equal((await submitQuote(payload)).ok, false);
  t.mock.method(globalThis, 'fetch', async () => { throw new Error('Offline'); });
  assert.equal((await submitQuote(payload)).ok, false);
  assert.equal(calls.length, 1);
  globalThis.window.gtag = () => { throw new Error('Analytics unavailable'); };
  t.mock.method(globalThis, 'fetch', async () => ({ status: 201 }));
  assert.equal((await submitQuote(payload)).ok, true);
});

test('contact events respect privacy controls and tolerate missing Analytics', (t) => {
  const calls = [];
  installGlobal(t, 'window', { gtag: (...args) => calls.push(args) });
  installGlobal(t, 'navigator', { doNotTrack: '1' });
  const event = { name: 'whatsapp_click', method: 'whatsapp', area: 'ventas', source: 'link' };
  trackConversion(event);
  globalThis.navigator = { globalPrivacyControl: true };
  trackConversion(event);
  assert.equal(calls.length, 0);
  globalThis.navigator = {};
  trackConversion(event);
  assert.deepEqual(calls[0], ['event', 'whatsapp_click', { method: 'whatsapp', transport_type: 'beacon', contact_area: 'ventas', contact_source: 'link' }]);
  globalThis.window = {};
  assert.doesNotThrow(() => trackConversion(event));
});
