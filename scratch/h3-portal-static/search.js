'use strict';
(() => {
  const form = document.querySelector('.search-form');
  const regionSource = document.querySelector('#region-data');
  if (!form || !regionSource) return;
  const regions = JSON.parse(regionSource.textContent);
  const services = regions.services;
  const allTypes = Object.values(services).flat().sort();
  const typesFor = category => Object.prototype.hasOwnProperty.call(services, category) ? services[category] : [];
  const categoryFor = type => Object.keys(services).find(category => services[category].includes(type)) || '';
  function updateTypes(category, selected = '') {
    const select = form.elements.type;
    if (!select) return;
    const types = category ? typesFor(category) : allTypes;
    const option = (value, label) => {
      const n = document.createElement('option'); n.value = value; n.textContent = label; return n;
    };
    select.replaceChildren(option('', 'すべてのサービス種別'), ...types.map(t => option(t, t)));
    select.value = types.includes(selected) ? selected : '';
  }
  form.elements.category.addEventListener('change', () => { updateTypes(form.elements.category.value); });
  updateTypes(form.elements.category.value);
  function updateWards(city, selected = '') {
    const select = form.elements.ward;
    const wards = regions.wards[city] || [];
    const option = (value, label) => {
      const n = document.createElement('option'); n.value = value; n.textContent = label; return n;
    };
    select.replaceChildren(option('', wards.length ? 'すべての行政区' : (city ? '行政区なし' : '市町村を選択してください')), ...wards.map(w => option(w, w)));
    select.disabled = !wards.length;
    select.value = wards.includes(selected) ? selected : '';
  }
  form.elements.city.addEventListener('change', () => {
    form.elements.area.value = '';
    updateWards(form.elements.city.value);
  });
  form.elements.ward.addEventListener('change', () => { form.elements.area.value = ''; });
  updateWards(form.elements.city.value);
  const source = document.querySelector('#facility-data');
  if (!source) return;
  const data = JSON.parse(source.textContent);
  const results = document.querySelector('#results');
  const pages = document.querySelector('#pages');
  const normalize = value => value.normalize('NFKC').toLocaleLowerCase('ja');
  const node = (tag, cls, text) => { const n = document.createElement(tag); n.className = cls; if (text !== undefined) n.textContent = text; return n; };
  function card(f) {
    const c = node('article', 'card'), top = node('div', 'card-top');
    const icon = node('span', 'service-icon', '⌂'); icon.setAttribute('aria-hidden','true');
    top.append(icon,node('span','badge',f.type));
    const title = node('h3',''), a = node('a','',f.name); a.href='/facilities/'+encodeURIComponent(f.slug)+'/'; title.append(a);
    const bottom = node('div','card-bottom'), detail = node('a','detail-link','詳細を見る'); detail.href=a.href; detail.setAttribute('aria-label',f.name+'の詳細を見る');
    bottom.append(node('span','',f.tel || '電話番号未掲載'),detail);
    c.append(top,node('p','eyebrow muted',f.area),title,node('p','address',f.address),bottom); return c;
  }
  function render(focus=false) {
    const p=new URLSearchParams(location.search), area=p.get('area')||'', city=p.get('city')||'', ward=p.get('ward')||'', category=p.get('category')||'', type=p.get('type')||'', q=(p.get('q')||p.get('keyword')||'').slice(0,200);
    // Keep exact legacy area filtering, including town names shared by cities.
    const legacy = regions.legacy[area] || [];
    const inferred = legacy.length === 1 ? legacy[0] : null;
    const selectedCity = city || (regions.cities.includes(area) ? area : inferred?.city || '');
    form.elements.city.value = selectedCity;
    updateWards(selectedCity, ward || (!city ? inferred?.ward || '' : ''));
    form.elements.category.value=category || categoryFor(type);
    updateTypes(form.elements.category.value, type);
    form.elements.area.value=area; form.elements.q.value=q;
    const words=normalize(q).trim().split(/\s+/u).filter(Boolean);
    const filtered=data.filter(f=>(!city||f.city===city)&&(!ward||f.ward===ward)&&(!area||f.area===area||f.city===area)&&(!category||typesFor(category).includes(f.type))&&(!type||f.type===type)&&words.every(w=>normalize([f.name,f.address,f.companyName,f.type].join(' ')).includes(w)));
    const count=Math.max(1,Math.ceil(filtered.length/12));
    const current=Math.max(1,Math.min(count,parseInt(p.get('page'),10)||1));
    results.replaceChildren(...filtered.slice((current-1)*12,current*12).map(card));
    document.querySelector('#result-count').textContent=filtered.length;
    document.querySelector('#range').textContent=filtered.length ? `${(current-1)*12+1}–${Math.min(current*12,filtered.length)}件を表示` : '';
    document.querySelector('#empty').hidden=filtered.length>0;
    pages.replaceChildren();
    for(let i=1;i<=count && filtered.length;i++) {
      const a=node('a','',String(i)), next=new URLSearchParams(p); next.set('page',String(i)); a.href='/facilities/?'+next.toString();
      a.setAttribute('aria-label',i+'ページ目'); if(i===current)a.setAttribute('aria-current','page');
      a.addEventListener('click',event=>{if(event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;event.preventDefault();history.pushState(null,'',a.href);render(true);}); pages.append(a);
    }
    if(focus){const status=document.querySelector('#search-status'); status.focus({preventScroll:true});status.scrollIntoView({block:'start'});}
  }
  form.addEventListener('submit',event=>{event.preventDefault();const p=new URLSearchParams();for(const key of ['city','ward','area','category','type','q']){const control=form.elements[key];const value=control.disabled?'':control.value.trim();if(value)p.set(key,value);}history.pushState(null,'','/facilities/'+(p.size?'?'+p.toString():''));render(true);});
  document.querySelector('#clear-search').addEventListener('click',event=>{event.preventDefault();history.pushState(null,'','/facilities/');render(true);});
  addEventListener('popstate',()=>render());render();
})();
