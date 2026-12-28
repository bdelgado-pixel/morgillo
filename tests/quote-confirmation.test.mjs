import { register } from 'node:module';
import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs';

register(new URL('./ts-ext-hook.mjs', import.meta.url));
const { prepareQuoteConfirmation } = await import('../lib/quote-confirmation.ts');
const guard = fs.readFileSync(new URL('../public/morgillo-quote-confirmation.js', import.meta.url), 'utf8');

test('only a recent receipt opens confirmation, and refresh cannot reuse it', () => {
  const values = new Map(), redirects = [], document = { documentElement: { dataset: {} } };
  const storage = { setItem: (k,v) => values.set(k,v), getItem: k => values.get(k), removeItem: k => values.delete(k) };
  const context = vm.createContext({ sessionStorage: storage, document, location: { replace: url => redirects.push(url) } });
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, 'sessionStorage');
  Object.defineProperty(globalThis, 'sessionStorage', { configurable:true, value:storage });
  try {
    vm.runInContext(guard, context);
    assert.deepEqual(redirects, ['/maquinaria/']);
    assert.equal(prepareQuoteConfirmation(), true);
    assert.deepEqual([...values.values()].map(JSON.parse).map(Object.keys), [['confirmedAt']]);
    vm.runInContext(guard, context);
    assert.equal(document.documentElement.dataset.quoteConfirmed, 'true');
    assert.equal(values.size, 0);
    document.documentElement.dataset = {};
    vm.runInContext(guard, context);
    assert.equal(redirects.length, 2);
    assert.equal(document.documentElement.dataset.quoteConfirmed, undefined);
    for (const value of ['broken', '{}', JSON.stringify({confirmedAt:Date.now()-300001}), JSON.stringify({confirmedAt:Date.now()+60000})]) {
      values.set('morgillo:quote-confirmation', value);
      vm.runInContext(guard, context);
      assert.equal(document.documentElement.dataset.quoteConfirmed, undefined);
    }
  } finally {
    if (descriptor) Object.defineProperty(globalThis, 'sessionStorage', descriptor);
    else delete globalThis.sessionStorage;
  }
});

test('blocked session storage preserves the existing success dialog fallback', () => {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, 'sessionStorage');
  Object.defineProperty(globalThis, 'sessionStorage', { configurable:true, get(){throw Error('Blocked');} });
  try { assert.equal(prepareQuoteConfirmation(), false); }
  finally {
    if (descriptor) Object.defineProperty(globalThis, 'sessionStorage', descriptor);
    else delete globalThis.sessionStorage;
  }
});
