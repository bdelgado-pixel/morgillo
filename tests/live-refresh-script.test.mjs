import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const source = fs.readFileSync(new URL('../public/morgillo-live-refresh.js', import.meta.url), 'utf8');

function boot(options = {}) {
  const calls = [];
  let now = options.now ?? 1_000_000;
  const listeners = new Set();
  const documentMock = {
    visibilityState: options.visibility ?? 'visible',
    currentScript: { dataset: options.dataset ?? {} },
    addEventListener(type, fn) { if (type === 'visibilitychange') listeners.add(fn); },
    removeEventListener(type, fn) { listeners.delete(fn); },
  };
  const windowMock = {
    location: { origin: 'https://morgillo.pe' },
    fetch: async (url) => {
      calls.push(String(url));
      if (String(url).includes('morgillo-config')) return new Response('{"backendUrl":"https://django.example"}', { status: 200 });
      if (String(url).includes('/api/campaigns')) return new Response('{"campaigns":[],"serverNow":"2026-11-20T00:00:00Z"}', { status: 200 });
      if (String(url).includes('/api/locations')) return new Response('{"locations":[]}', { status: 200 });
      if (String(url).includes('/api/metrics')) return new Response(null, { status: 204 });
      return new Response('missing', { status: 404 });
    },
  };
  const context = {
    window: windowMock,
    document: documentMock,
    Response,
    URL,
    Promise,
    DOMException,
    Date: class extends Date {
      static now() { return now; }
    },
    Number,
    Error,
    String,
    console,
  };
  context.globalThis = context;
  vm.runInNewContext(source, context);
  return {
    calls,
    fetch: windowMock.fetch,
    setNow(value) { now = value; },
    emit(state) {
      documentMock.visibilityState = state;
      for (const fn of [...listeners]) fn();
    },
  };
}

test('the published gate shares config and blocks the old polling loop', async () => {
  const page = boot();
  const config = await Promise.all([page.fetch('/morgillo-config.json'), page.fetch('/morgillo-config.json')]);
  assert.equal((await config[0].json()).backendUrl, 'https://django.example');
  assert.equal((await config[1].json()).backendUrl, 'https://django.example');
  assert.equal(page.calls.filter((url) => url.includes('morgillo-config')).length, 1);

  await Promise.all([
    page.fetch('https://django.example/api/campaigns/'),
    page.fetch('https://django.example/api/campaigns/'),
    page.fetch('https://django.example/api/locations/'),
  ]);
  assert.equal(page.calls.filter((url) => url.includes('/api/campaigns')).length, 1);
  assert.equal(page.calls.filter((url) => url.includes('/api/locations')).length, 1);

  for (let i = 0; i < 20; i += 1) {
    await page.fetch('https://django.example/api/campaigns/');
    await page.fetch('https://django.example/api/locations/');
  }
  assert.equal(page.calls.filter((url) => url.includes('/api/campaigns')).length, 1);
  assert.equal(page.calls.filter((url) => url.includes('/api/locations')).length, 1);

  page.setNow(1_000_000 + 5 * 60 * 1000);
  page.emit('hidden');
  await page.fetch('https://django.example/api/campaigns/');
  assert.equal(page.calls.filter((url) => url.includes('/api/campaigns')).length, 1, 'hidden tab keeps the cached campaigns');
  page.emit('visible');
  await page.fetch('https://django.example/api/campaigns/');
  await page.fetch('https://django.example/api/locations/');
  assert.equal(page.calls.filter((url) => url.includes('/api/campaigns')).length, 2);
  assert.equal(page.calls.filter((url) => url.includes('/api/locations')).length, 1, 'locations wait until the visitor has been away for 10 minutes');

  page.setNow(1_000_000 + 10 * 60 * 1000);
  await page.fetch('https://django.example/api/locations/');
  assert.equal(page.calls.filter((url) => url.includes('/api/locations')).length, 1, 'staying on the tab does not refresh locations');
  page.emit('hidden');
  page.emit('visible');
  await page.fetch('https://django.example/api/locations/');
  assert.equal(page.calls.filter((url) => url.includes('/api/locations')).length, 2);

  const posted = await page.fetch('https://django.example/api/metrics/', { method: 'POST', body: '{}' });
  assert.equal(posted.status, 204);
  assert.equal(page.calls.filter((url) => url.includes('/api/metrics')).length, 1);
  const media = await page.fetch('https://django.example/api/media/123/');
  assert.equal(media.status, 404);
  assert.equal(page.calls.filter((url) => url.includes('/api/media')).length, 1);
});
