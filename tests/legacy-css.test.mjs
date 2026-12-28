import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = new URL('../', import.meta.url);
function sourceFiles(directory) {
  if (directory instanceof URL) directory = fileURLToPath(directory);
  return fs.readdirSync(directory, { withFileTypes: true }).flatMap(entry => {
    const file = path.join(directory, entry.name);
    return entry.isDirectory() ? sourceFiles(file) : /\.(tsx?|jsx?|json)$/.test(file) ? [file] : [];
  });
}

test('archived design classes are not silently reused without their styles', () => {
  const archive = fs.readFileSync(new URL('app/styles/archive/legacy-design.css', root), 'utf8');
  const legacyClasses = [...new Set([...archive.matchAll(/\.(morgillo-[\w-]+|hero-reveal[\w-]*)/g)].map(match => match[1]))]
    .filter(name => name !== 'morgillo-container');
  assert.ok(legacyClasses.length > 400);
  for (const directory of ['app', 'components', 'lib', 'data', 'public']) {
    for (const file of sourceFiles(new URL(`${directory}/`, root))) {
      const source = fs.readFileSync(file, 'utf8');
      for (const name of legacyClasses) assert.ok(!source.includes(name), `Restore scoped styles before using ${name} in ${file}`);
    }
  }
});

test('shared stylesheet preserves current base styles and does not import the archive', () => {
  const shared = fs.readFileSync(new URL('app/globals.css', root), 'utf8');
  assert.ok(!/@import[^;]*legacy-design/.test(shared));
  for (const selector of [':root', '.morgillo-container', '.button-red', '.mg-page', '@font-face', 'prefers-reduced-motion']) {
    assert.ok(shared.includes(selector), selector);
  }
});
