import test from 'node:test';
import assert from 'node:assert/strict';
import {collectMedia,mapMedia,assetExtension,validSnapshot} from '../scripts/static-assets.mjs';
import {publicBackendUrl,campaignPath,liveCampaigns} from '../lib/static-runtime.ts';
const id='12345678-1234-1234-1234-123456789abc';
test('all public media references are collected and rewritten without touching external links',()=>{
 const data={site:{logo:`/cms-media/${id}`},products:[{documents:[{url:`/cms-media/${id}`}]}],href:'https://wa.me/51994974243'};
 assert.deepEqual([...collectMedia(data)],[id]);
 const result=mapMedia(data,{[id]:`/cms-assets/${id}.pdf`});
 assert.equal(result.products[0].documents[0].url,`/cms-assets/${id}.pdf`);
 assert.equal(result.href,data.href);
});
test('an HTML error cannot be published as an image or PDF',()=>{
 assert.throws(()=>assetExtension(Buffer.from('<html>Error</html>'),'image/webp'));
 assert.throws(()=>assetExtension(Buffer.from(''),'application/pdf'));
 assert.equal(assetExtension(Buffer.from('%PDF-1.7 sample'),'application/pdf'),'pdf');
});
test('incomplete CMS responses fail instead of producing an empty catalogue',()=>{
 assert.ok(!validSnapshot({site:{name:'Morgillo'},products:[]}));
});
test('runtime backend address cannot contain credentials or an insecure URL',()=>{
 for(const value of ['',null,'http://localhost:8000','https://user:secret@example.com','https://example.com/api/'])assert.equal(publicBackendUrl(value),'');
 assert.equal(publicBackendUrl('https://backend.example.com/'),'https://backend.example.com');
});
test('campaign paths keep their meaning after trailing slash export',()=>{
 assert.equal(campaignPath('/servicios/'),campaignPath('/servicios'));
 assert.equal(campaignPath('/'),'/');
});
test('new campaign images point to Django without requiring a Next.js media proxy',()=>{
 const campaign={desktopImage:`/cms-media/${id}`,mobileImage:`/cms-media/${id}`};
 assert.equal(liveCampaigns([campaign],'https://backend.example.com')[0].desktopImage,`https://backend.example.com/api/media/${id}/`);
});
