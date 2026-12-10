// Execute the shipped search script against a minimal DOM, without a browser/server.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const root = path.resolve(__dirname, '../h3-portal-static');
const html = fs.readFileSync(path.join(root, 'dist/facilities/index.html'), 'utf8');
const extract = id => JSON.parse(html.match(new RegExp(`id="${id}">(.*?)</script>`))[1]);
const data = extract('facility-data'), regions = extract('region-data');
const script = fs.readFileSync(path.join(root, 'search.js'), 'utf8');
class Element {
  constructor() { this.value = ''; this.children = []; this.events = {}; this.attributes = {}; this.disabled = false; }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  setAttribute(k, v) { this.attributes[k] = v; }
  addEventListener(k, fn) { this.events[k] = fn; }
  focus() {}
  scrollIntoView() {}
}
function load(query = '', home = false) {
  const form = new Element();
  form.elements = Object.fromEntries(['city','ward','area','category','type','q'].map(k => [k, new Element()]));
  if (home) delete form.elements.type;
  const nodes = Object.fromEntries(['results','pages','result-count','range','empty','clear-search','search-status'].map(k => ['#'+k, new Element()]));
  nodes['.search-form'] = form;
  nodes['#region-data'] = {textContent: JSON.stringify(regions)};
  if (!home) nodes['#facility-data'] = {textContent: JSON.stringify(data)};
  const location = {search: query}, globalEvents = {};
  const context = {URLSearchParams, location, document: {querySelector: k => nodes[k] || null, createElement: () => new Element()},
    history: {pushState: (_, __, url) => {location.search = new URL(url, 'https://test.invalid').search;}},
    addEventListener: (k, fn) => {globalEvents[k] = fn;}};
  vm.runInNewContext(script, context);
  return {form, nodes, location, globalEvents, count: () => Number(nodes['#result-count'].textContent),
    submit: () => form.events.submit({preventDefault(){}}),
    selectCity: city => {form.elements.city.value = city; form.elements.city.events.change();}};
}
let checks = 0;
function equal(a, b) {assert.deepEqual(a,b); checks++;}
equal(load().count(), 3040);
equal(load().nodes['#results'].children.length, 12);
for (const city of regions.cities) equal(load('?city='+encodeURIComponent(city)).count(), data.filter(f=>f.city===city).length);
for (const ward of regions.wards['福岡市']) {
  const s=load('?city='+encodeURIComponent('福岡市')+'&ward='+encodeURIComponent(ward));
  equal(s.count(), data.filter(f=>f.city==='福岡市'&&f.ward===ward).length);
  equal(s.form.elements.ward.value, ward);
}
// Every legacy area retains its exact old result set (including town-only names).
for (const area of Object.keys(regions.legacy)) {
  const s=load('?area='+encodeURIComponent(area));
  equal(s.count(), data.filter(f=>f.area===area).length);
  s.submit(); equal(s.count(), data.filter(f=>f.area===area).length);
}
for (const city of regions.cities) equal(load('?area='+encodeURIComponent(city)).count(),data.filter(f=>f.city===city).length);
for (const type of new Set(data.map(f=>f.type))) equal(load('?type='+encodeURIComponent(type)).count(),data.filter(f=>f.type===type).length);
let s=load('?area='+encodeURIComponent('福岡市城南区'));
equal(s.count(),116); equal(s.form.elements.city.value,'福岡市'); equal(s.form.elements.ward.value,'城南区');
s.selectCity('春日市'); equal(s.form.elements.area.value,''); equal(s.form.elements.ward.value,''); equal(s.form.elements.ward.disabled,true);
s.submit(); equal(s.count(),92);
s.selectCity('福岡市'); s.form.elements.ward.value='早良区'; s.form.elements.ward.events.change(); s.form.elements.type.value='訪問介護'; s.form.elements.q.value='ももの木'; s.submit();
equal(s.count(),1);
s.nodes['#clear-search'].events.click({preventDefault(){}}); equal(s.count(),3040); equal(s.form.elements.ward.disabled,true);
s.location.search='?city='+encodeURIComponent('福岡市')+'&ward='+encodeURIComponent('城南区'); s.globalEvents.popstate(); equal(s.count(),116);
s=load('?city='+encodeURIComponent('春日市')+'&page=2'); equal(s.nodes['#range'].textContent,'13–24件を表示');
s.nodes['#pages'].children[0].events.click({preventDefault(){}}); equal(s.nodes['#range'].textContent,'1–12件を表示'); equal(s.count(),92);
s=load('?city='+encodeURIComponent('古賀市')+'&q='+encodeURIComponent('存在しない検索語987654')); equal(s.count(),0); equal(s.nodes['#empty'].hidden,false);
equal(load('?area=unknown').count(),0);
equal(load('?city='+encodeURIComponent('春日市')+'&ward='+encodeURIComponent('早良区')).count(),0);
const sample=data.find(f=>f.city==='太宰府市');
equal(load('?keyword='+encodeURIComponent(sample.name)).count(),data.filter(f=>[f.name,f.address,f.companyName,f.type].join(' ').normalize('NFKC').toLocaleLowerCase('ja').includes(sample.name.normalize('NFKC').toLocaleLowerCase('ja'))).length);
const home=load('',true); equal(home.form.elements.ward.disabled,true); home.selectCity('福岡市'); equal(home.form.elements.ward.children.length,8); home.form.elements.ward.value='中央区'; home.selectCity('糸島市'); equal(home.form.elements.ward.value,''); equal(home.form.elements.ward.disabled,true);
equal(home.form.events.submit,undefined); // Home retains native GET navigation.
// Category tests appended below.
console.log(`Regional regression PASS: ${checks} assertions; city/ward, all legacy areas, all service types, keyword, pagination, clearing, back navigation, home form.`);

const services = regions.services;
const expected = {"訪問サービス": 1228, "通所サービス": 686, "居宅介護支援": 637, "入居施設": 243, "短期入所": 79, "福祉用具": 97, "その他のサービス": 70};
equal(Object.keys(services),Object.keys(expected));
for(const [category,count] of Object.entries(expected)) {
  const state=load('?category='+encodeURIComponent(category));
  equal(state.count(),count);
  equal(state.form.elements.category.value,category);
  equal(state.form.elements.type.children.slice(1).map(n=>n.value),services[category]);
  for(const type of services[category]) {
    const count=data.filter(f=>f.type===type).length;
    const direct=load('?type='+encodeURIComponent(type));
    equal(direct.count(),count); equal(direct.form.elements.category.value,category); equal(direct.form.elements.type.value,type);
    direct.submit(); equal(direct.count(),count);
    equal(load('?category='+encodeURIComponent(category)+'&type='+encodeURIComponent(type)).count(),count);
  }
  for(const city of regions.cities) {
    equal(load('?city='+encodeURIComponent(city)+'&category='+encodeURIComponent(category)).count(),data.filter(f=>f.city===city&&services[category].includes(f.type)).length);
  }
}
equal(Object.values(expected).reduce((a,b)=>a+b,0),3040);
equal(services['その他のサービス'].includes('小規模多機能型居宅介護'),true);
equal(services['その他のサービス'].includes('地域包括支援センター'),true);
equal(services['居宅介護支援'].includes('介護予防支援事業所'),true);
equal(services['居宅介護支援'].includes('指定介護予防支援事業所'),true);
let catState=load('?city='+encodeURIComponent('福岡市')+'&ward='+encodeURIComponent('早良区')+'&type='+encodeURIComponent('訪問介護')+'&q='+encodeURIComponent('ももの木'));
catState.form.elements.category.value='通所サービス';catState.form.elements.category.events.change();
equal(catState.form.elements.type.value,'');equal(catState.form.elements.city.value,'福岡市');equal(catState.form.elements.ward.value,'早良区');equal(catState.form.elements.q.value,'ももの木');
catState.form.elements.q.value='';catState.submit();equal(catState.count(),41);
catState.form.elements.category.value='';catState.form.elements.category.events.change();equal(catState.form.elements.type.children.length,39);catState.submit();equal(catState.count(),170);
catState.location.search='?category='+encodeURIComponent('居宅介護支援');catState.globalEvents.popstate();equal(catState.count(),637);
catState.nodes['#clear-search'].events.click({preventDefault(){}});equal(catState.count(),3040);equal(catState.form.elements.category.value,'');equal(catState.form.elements.type.value,'');
catState=load('?category='+encodeURIComponent('訪問サービス')+'&page=2');equal(catState.nodes['#range'].textContent,'13–24件を表示');catState.nodes['#pages'].children[0].events.click({preventDefault(){}});equal(catState.count(),1228);equal(new URLSearchParams(catState.location.search).get('category'),'訪問サービス');
for(const c of ['unknown','__proto__','constructor']) equal(load('?category='+encodeURIComponent(c)).count(),0);
equal(load('?category='+encodeURIComponent('短期入所')+'&type='+encodeURIComponent('訪問介護')).count(),0);
const top=load('',true);top.form.elements.category.value='入居施設';top.form.elements.category.events.change();equal(top.form.elements.type,undefined);equal(top.form.events.submit,undefined);top.selectCity('福岡市');equal(top.form.elements.ward.disabled,false);
console.log(`PASS: ${checks} total assertions including 7 categories, 36 official types, old URLs and regional regressions.`);

const kitakyushu={'小倉北区':72,'小倉南区':66,'戸畑区':18,'門司区':27,'八幡西区':72,'八幡東区':19,'若松区':18};
equal(regions.wards['北九州市'],Object.keys(kitakyushu));
for(const [ward,count] of Object.entries(kitakyushu)) {
  const state=load('?city='+encodeURIComponent('北九州市')+'&ward='+encodeURIComponent(ward));
  equal(state.count(),count);equal(state.form.elements.ward.value,ward);
  equal(load('?area='+encodeURIComponent('北九州市'+ward)).count(),count);
  for(const category of Object.keys(services)) equal(load('?city='+encodeURIComponent('北九州市')+'&ward='+encodeURIComponent(ward)+'&category='+encodeURIComponent(category)).count(),category==='訪問サービス'?count:0);
}
let k=load('?city='+encodeURIComponent('北九州市')+'&ward='+encodeURIComponent('小倉北区'));
k.selectCity('福岡市');equal(k.form.elements.ward.value,'');k.submit();equal(k.count(),1117);
k.selectCity('北九州市');k.submit();equal(k.count(),292);
k.selectCity('久留米市');equal(k.form.elements.ward.disabled,true);k.submit();equal(k.count(),710);
for(const [type,city,count] of [['看護小規模多機能型居宅介護','久留米市',16],['看護小規模多機能型居宅介護（複合型サービス）','小郡市',1]]) {
 equal(services['その他のサービス'].includes(type),true);
 equal(load('?city='+encodeURIComponent(city)+'&category='+encodeURIComponent('その他のサービス')+'&type='+encodeURIComponent(type)).count(),count);
}
console.log(`FINAL PASS: ${checks} assertions for 3040 records, 12 cities, both warded cities, 38 official types and legacy URLs.`);
