import { register } from 'node:module';
import test from 'node:test';
import assert from 'node:assert/strict';
import { mock } from 'node:test';

register(new URL('./ts-ext-hook.mjs', import.meta.url));
const live = await import('../lib/live-data.ts');

const branch = { id: 'sede-nueva', nombre: 'Sede nueva', region: 'Perú', tipo: 'sucursal', coordinates: [-76.3, -6.5] };
const campaign = { id: 'camp', desktopImage: '/cms-media/12345678-1234-1234-1234-123456789abc', mobileImage: '/foto.webp' };

function installDocument() {
  const listeners = new Set();
  const documentMock = {
    visibilityState: 'visible',
    addEventListener(type, fn) { if (type === 'visibilitychange') listeners.add(fn); },
    removeEventListener(type, fn) { if (type === 'visibilitychange') listeners.delete(fn); },
  };
  globalThis.document = documentMock;
  return {
    emit(state) {
      documentMock.visibilityState = state;
      for (const fn of [...listeners]) fn();
    },
  };
}

async function flush() {
  for (let i = 0; i < 20; i += 1) await Promise.resolve();
}

test('campaigns, locations and config share one read and then wait out their intervals', async () => {
  live.resetLiveDataForTests();
  mock.timers.enable({ apis: ['setTimeout', 'setInterval', 'Date'] });
  const page = installDocument();
  const calls = [];
  globalThis.fetch = async (url) => {
    calls.push(String(url));
    if (String(url).includes('morgillo-config')) {
      return new Response(JSON.stringify({ backendUrl: 'https://backend.example/' }), { status: 200 });
    }
    if (String(url).includes('/api/campaigns/')) {
      return new Response(JSON.stringify({ campaigns: [campaign], serverNow: '2026-11-20T00:00:00Z' }), { status: 200 });
    }
    if (String(url).includes('/api/locations/')) {
      return new Response(JSON.stringify({ locations: [branch] }), { status: 200 });
    }
    return new Response('', { status: 404 });
  };
  try {
    const seen = [];
    const stopHome = live.subscribeCampaigns(true, (data) => seen.push(['home', data.serverNow, data.campaigns[0].desktopImage]));
    const stopPopup = live.subscribeCampaigns(true, (data) => seen.push(['popup', data.serverNow]));
    const locations = [];
    const stopLocations = live.watchLocations({
      staticExport: true,
      origin: 'https://morgillo.pe',
      onLocations: (next) => locations.push(next),
    });
    await flush();
    assert.equal(calls.filter((url) => url.includes('morgillo-config')).length, 1);
    assert.equal(calls.filter((url) => url.includes('/api/campaigns/')).length, 1);
    assert.equal(calls.filter((url) => url.includes('/api/locations/')).length, 1);
    assert.deepEqual(locations, [[branch]]);
    assert.equal(seen.filter((item) => item[0] === 'home').length, 1);
    assert.equal(seen.filter((item) => item[0] === 'popup').length, 1);
    assert.equal(seen[0][2], 'https://backend.example/api/media/12345678-1234-1234-1234-123456789abc/');

    page.emit('hidden');
    page.emit('visible');
    mock.timers.tick(30_000);
    await flush();
    assert.equal(calls.filter((url) => url.includes('/api/campaigns/')).length, 1);
    assert.equal(calls.filter((url) => url.includes('/api/locations/')).length, 1);
    assert.equal(calls.filter((url) => url.includes('morgillo-config')).length, 1);

    page.emit('hidden');
    mock.timers.tick(live.CAMPAIGN_REFRESH_MS);
    await flush();
    assert.equal(calls.filter((url) => url.includes('/api/campaigns/')).length, 1, 'a hidden tab does not refresh campaigns');
    page.emit('visible');
    await flush();
    assert.equal(calls.filter((url) => url.includes('/api/campaigns/')).length, 2);
    assert.equal(calls.filter((url) => url.includes('/api/locations/')).length, 1, 'five minutes is not enough to refresh locations');

    page.emit('hidden');
    mock.timers.tick(live.LOCATION_REFRESH_MS);
    await flush();
    assert.equal(calls.filter((url) => url.includes('/api/locations/')).length, 1, 'locations do not poll on a timer');
    page.emit('visible');
    await flush();
    assert.equal(calls.filter((url) => url.includes('/api/locations/')).length, 2);
    assert.equal(calls.filter((url) => url.includes('morgillo-config')).length, 1);

    stopHome();
    stopPopup();
    stopLocations();
  } finally {
    live.resetLiveDataForTests();
    mock.timers.reset();
  }
});

test('a failed config read is not retried on the next campaign subscriber', async () => {
  live.resetLiveDataForTests();
  const calls = [];
  globalThis.fetch = async (url) => {
    calls.push(String(url));
    return new Response('', { status: 503 });
  };
  installDocument();
  const stop = live.subscribeCampaigns(true, () => {});
  await flush();
  const again = live.subscribeCampaigns(true, () => {});
  await flush();
  assert.equal(calls.length, 1);
  stop();
  again();
  live.resetLiveDataForTests();
});
