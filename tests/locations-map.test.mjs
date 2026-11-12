import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const sedesMorgillo=JSON.parse(readFileSync(new URL('./fixtures/locations.json',import.meta.url)));

import {focusMap,mapLocationNodes,overviewCamera,projectLocation,screenPoint} from '../lib/locations-map.ts';

const branches=sedesMorgillo;
test('map clusters preserve every location once, at their actual city centroid',()=>{
 const nodes=mapLocationNodes(branches,1);
 assert.equal(nodes.length,8);
 assert.deepEqual(nodes.flatMap(n=>n.branches.map(b=>b.id)).sort(),branches.map(b=>b.id).sort());
 const north=nodes.find(n=>n.branches.some(b=>b.id==='tarapoto'));
 assert.equal(north.branches.length,3);
 for(let axis=0;axis<2;axis++) assert.equal(north.coordinates[axis],north.branches.reduce((sum,b)=>sum+b.coordinates[axis],0)/3);
});
test('north expands at zoom while Lima and Callao keep separate choices in one city cluster',()=>{
 const nodes=mapLocationNodes(branches,2.8);
 assert.equal(nodes.length,10);
 for(const id of ['tarapoto','nueva-cajamarca','bellavista']) assert.equal(nodes.find(n=>n.id===id).branches.length,1);
 assert.deepEqual(nodes.find(n=>n.id==='callao-lima').branches.map(b=>b.id).sort(),['callao','lima']);
 assert.deepEqual(nodes.flatMap(n=>n.branches.map(b=>b.id)).sort(),branches.map(b=>b.id).sort());
});
test('map projection and camera use the same coordinate system and keep zoom within Peru bounds',()=>{
 const point=[-79.05,-8.03];
 assert.deepEqual(screenPoint(point,overviewCamera),projectLocation(point));
 const close=focusMap(point,2.8);
 assert.deepEqual(screenPoint(point,close),[325,350]);
 assert.deepEqual(focusMap(point,0),overviewCamera);
 const edge=focusMap([-180,90],100);
 assert.equal(edge.zoom,3.5);
 assert.equal(edge.x,325/3.5);
 assert.equal(edge.y,-80+430/3.5);
});
