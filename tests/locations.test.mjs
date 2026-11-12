import test from 'node:test';
import assert from 'node:assert/strict';
import {branchMapsHref} from '../data/locations.ts';
import {readFileSync} from 'node:fs';
const sedesMorgillo=JSON.parse(readFileSync(new URL('./fixtures/locations.json',import.meta.url)));


test('Lima warehouses and Bellavista construction never send visitors to an invented address',()=>{
 const lima=sedesMorgillo.find(s=>s.id==='lima');
 const bellavista=sedesMorgillo.find(s=>s.id==='bellavista');
 assert.equal(lima.tipo,'almacen');
 assert.equal(bellavista.tipo,'construccion');
 assert.equal(bellavista.region,'San Martín');
 assert.equal(branchMapsHref(lima),undefined);
 assert.equal(branchMapsHref(bellavista),undefined);
});
test('Chiclayo and Lambayeque are one site, and confirmed street numbers survive Maps encoding',()=>{
 const chiclayo=sedesMorgillo.filter(s=>s.direccion?.includes('Mocce'));
 assert.equal(chiclayo.length,1);
 assert.equal(chiclayo[0].id,'chiclayo');
 for(const [id,street] of [['trujillo','Av. Ramón Castilla 1110'],['nueva-cajamarca','Av. Cajamarca Sur 1141']]) {
  const sede=sedesMorgillo.find(s=>s.id===id);
  const url=new URL(branchMapsHref(sede));
  assert.equal(url.hostname,'www.google.com');
  assert.ok(url.searchParams.get('query').startsWith(street));
 }
});
