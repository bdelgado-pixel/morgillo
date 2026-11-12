import test from 'node:test';
import assert from 'node:assert/strict';
import {parseLocations,locationsEndpoint,safeVideoUrl} from '../lib/locations.ts';
import {mapLocationNodes} from '../lib/locations-map.ts';

const branch={id:'sede-nueva',nombre:'Sede nueva',region:'Perú',tipo:'sucursal',coordinates:[-76.3,-6.5]};
test('an empty CMS list clears locations; a malformed response never replaces the last valid copy',()=>{
 assert.deepEqual(parseLocations([]),[]);
 assert.equal(parseLocations(undefined),null);
 assert.equal(parseLocations([branch,branch]),null);
 assert.equal(parseLocations([{...branch,coordinates:[NaN,0]}]),null);
 assert.equal(parseLocations([{...branch,tipo:'otro'}]),null);
 assert.equal(parseLocations([{...branch,id:'../admin'}]),null);
 assert.deepEqual(parseLocations([{...branch,coordinates:null}]),[{...branch,coordinates:null}]);
});
test('new CMS locations cluster by proximity and missing coordinates never invent a map pin',()=>{
 const nodes=mapLocationNodes([branch,{...branch,id:'otra',coordinates:[-76.3001,-6.5001]},{...branch,id:'sin-punto',coordinates:null}],3.5);
 assert.equal(nodes.length,1);
 assert.equal(nodes[0].branches.length,2);
 assert.deepEqual(nodes[0].branches.map(b=>b.id).sort(),['otra','sede-nueva']);
});
test('the static frontend reads only a safe backend origin; local HTTP is exclusive to local previews',()=>{
 assert.equal(locationsEndpoint('https://backend.example/','https://morgillo.pe'),'https://backend.example/api/locations/');
 for(const value of ['http://backend.example','https://u:password@backend.example','https://backend.example/admin','javascript:alert(1)','http://127.0.0.1:8001']) assert.equal(locationsEndpoint(value,'https://morgillo.pe'),'');
 assert.equal(locationsEndpoint('http://127.0.0.1:8001','http://127.0.0.1:3101'),'http://127.0.0.1:8001/api/locations/');
 assert.equal(safeVideoUrl('javascript:alert(1)'), '');
});
