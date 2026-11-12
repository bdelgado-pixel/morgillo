import test from 'node:test';
import assert from 'node:assert/strict';
import {compatibleCategory, compareProducts, productHP, matchesProductSearch, productInquiry} from '../lib/catalog.ts';
const product=(brandId,category,model,specifications=[])=>({id:model,slug:model,name:model,model,brandId,category,specifications,images:[],documents:[],description:'',published:true,featured:false,mock:false});
const hp=(value,unit='HP',label='Potencia del motor')=>({label,value,unit});
test('construction groups Kobelco before Bull and sorts power inside each brand',()=>{
 const p=[product('bull','construccion','HD100',[hp('100')]),product('kobelco','construccion','SK260',[hp('177')]),product('bull','construccion','AV490',[hp('49,5')]),product('kobelco','construccion','SK35',[hp('22,9')])];
 assert.deepEqual(p.sort(compareProducts).map(p=>p.model),['SK35','SK260','AV490','HD100']);
});
test('brand changes repair incompatible categories while compatible choices remain intact',()=>{
 const p=[product('kubota','agricola','M108S'),product('kobelco','construccion','SK210'),product('kubota','implementos','implemento')];
 assert.equal(compatibleCategory(p,'agricola','kobelco'),'construccion');
 assert.equal(compatibleCategory(p,'implementos','kubota'),'implementos');
 assert.equal(compatibleCategory(p,'','kobelco'),'');
 assert.equal(compatibleCategory(p,'construccion','unknown'),'construccion');
});
test('power is numeric, converts kW/CV and prefers engine to PTO',()=>{
 assert.equal(productHP(product('kubota','agricola','tractor',[hp('19,2','HP','Potencia TDF'),hp('24')])),24);
 assert.equal(productHP(product('kobelco','construccion','SK',[hp('132','kW')])),132*1.341022);
 const converted=productHP(product('kubota','agricola','A',[hp('100','CV')]));
 assert.ok(Math.abs(converted-98.632)<1e-9);
});
test('missing power stays last and never becomes a fictional zero HP',()=>{
 const p=[product('kobelco','construccion','SK350'),product('kobelco','construccion','SK210'),product('kobelco','construccion','SK35',[hp('22.9')])];
 assert.deepEqual(p.sort(compareProducts).map(p=>p.model),['SK35','SK210','SK350']);
 assert.equal(productHP(p[1]),Infinity);
});

test('catalog search matches separated words, model numbers and crop terms', () => {
 const tractor = {...product('kubota', 'agricola', 'M108S'), name: 'Tractor Kubota M108S'};
 const harvester = {...product('kubota', 'agricola', 'DC70G'), name: 'Cosechadora Kubota DC70G'};
 assert.equal(matchesProductSearch(tractor, 'tractor kubota 108'), true);
 assert.equal(matchesProductSearch(tractor, 'Kubota, 108 tractor'), true);
 assert.equal(matchesProductSearch(tractor, 'tractor kubota 10'), false);
 assert.equal(matchesProductSearch(harvester, 'cosechadora para arroz'), true);
 assert.equal(matchesProductSearch(tractor, 'arroz'), false);
});

test('inquiry includes the model once and keeps a model missing from the title', () => {
 assert.equal(productInquiry({name: 'Excavadora Kobelco SK210', model: 'sk210'}), 'Hola, quisiera información sobre Excavadora Kobelco SK210.');
 assert.equal(productInquiry({name: 'Excavadora Kobelco', model: 'SK210'}), 'Hola, quisiera información sobre Excavadora Kobelco SK210.');
});
