import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { segmentAlias, writeSegmentAliases } from '../scripts/static-segment-aliases.mjs';

test('nested Windows segment paths match the filename requested by the router', () => {
  assert.equal(segmentAlias('servicios\\__next.servicios\\__PAGE__.txt'), 'servicios/__next.servicios.__PAGE__.txt');
  assert.equal(segmentAlias('maquinaria/kubota-m108s/__next.maquinaria/$d$slug/__PAGE__.txt'),
    'maquinaria/kubota-m108s/__next.maquinaria.$d$slug.__PAGE__.txt');
  for (const file of ['index.txt', '__next._tree.txt', 'maquinaria/__next._full.txt', 'images/photo.webp']) {
    assert.equal(segmentAlias(file), null);
  }
});

test('segment aliases preserve payload bytes, work twice and reject conflicting files', async t => {
  const directory = await fs.mkdtemp(path.join(os.tmpdir(), 'morgillo-segments-'));
  t.after(() => fs.rm(directory, { recursive: true, force: true }));
  const source = path.join(directory, 'servicios/__next.servicios/__PAGE__.txt');
  await fs.mkdir(path.dirname(source), { recursive: true });
  const payload = Buffer.from('0:["segment","Servicio técnico"]\n');
  await fs.writeFile(source, payload);
  const target = path.join(directory, 'servicios/__next.servicios.__PAGE__.txt');
  assert.equal(await writeSegmentAliases(directory), 1);
  assert.deepEqual(await fs.readFile(target), payload);
  assert.deepEqual(await fs.readFile(source), payload);
  assert.equal(await writeSegmentAliases(directory), 1);
  await fs.writeFile(target, 'Different payload');
  await assert.rejects(writeSegmentAliases(directory), /Conflicto de segmento/);
});
