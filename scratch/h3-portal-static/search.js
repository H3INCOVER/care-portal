'use strict';
(() => {
  const source = document.querySelector('#facility-data');
  if (!source) return;
  const data = JSON.parse(source.textContent);
  const form = document.querySelector('.search-form');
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
    const p=new URLSearchParams(location.search), area=p.get('area')||'', type=p.get('type')||'', q=(p.get('q')||p.get('keyword')||'').slice(0,200);
    form.elements.area.value=area; form.elements.type.value=type; form.elements.q.value=q;
    const words=normalize(q).trim().split(/\s+/u).filter(Boolean);
    const filtered=data.filter(f=>(!area||f.area===area)&&(!type||f.type===type)&&words.every(w=>normalize([f.name,f.address,f.companyName,f.type].join(' ')).includes(w)));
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
  form.addEventListener('submit',event=>{event.preventDefault();const p=new URLSearchParams();for(const key of ['area','type','q']){const value=form.elements[key].value.trim();if(value)p.set(key,value);}history.pushState(null,'','/facilities/'+(p.size?'?'+p.toString():''));render(true);});
  document.querySelector('#clear-search').addEventListener('click',event=>{event.preventDefault();history.pushState(null,'','/facilities/');render(true);});
  addEventListener('popstate',()=>render());render();
})();
