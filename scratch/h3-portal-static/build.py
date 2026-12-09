from pathlib import Path
import csv, html, json, shutil, zipfile
from urllib.parse import quote, urlparse

ROOT=Path(__file__).resolve().parent
MASTER=ROOT.parents[1]/'data/facilities.csv'
DATA=ROOT/'data/facilities.csv'
OUT=ROOT/'dist'
def e(s): return html.escape(str(s or ''),quote=True)
def link(f): return '/facilities/'+f['slug']+'/'
def card(f):
    return f'''<article class="card"><div class="card-top"><span class="service-icon" aria-hidden="true">⌂</span><span class="badge">{e(f['type'])}</span></div><p class="eyebrow muted">{e(f['area'])}</p><h3><a href="{link(f)}">{e(f['name'])}</a></h3><p class="address">{e(f['address'])}</p><div class="card-bottom"><span>{e(f['tel'] or '電話番号未掲載')}</span><a class="detail-link" href="{link(f)}">詳細を見る</a></div></article>'''
def form(rows):
    areas=sorted({f['area'] for f in rows}); types=sorted({f['type'] for f in rows})
    opts=lambda values: ''.join(f'<option value="{e(x)}">{e(x)}</option>' for x in values)
    return f'''<form class="search-form" action="/facilities/" method="get" role="search"><div class="field"><label for="area">地域</label><select id="area" name="area"><option value="">掲載地域すべて</option>{opts(areas)}</select></div><div class="field"><label for="type">介護サービス種別</label><select id="type" name="type"><option value="">すべてのサービス</option>{opts(types)}</select></div><div class="field keyword"><label for="q">キーワード</label><input id="q" name="q" type="search" maxlength="200" placeholder="事業所名・住所など"></div><button class="button" type="submit">検索する</button></form>'''
HEADER='''<a class="skip" href="#main">本文へ移動</a><header class="header"><div class="wrap header-inner"><a class="brand" href="/"><span class="brand-mark">H3<span>incover</span></span><span>H3 Incover Portal<small>地域の介護事業所情報ポータル</small></span></a><nav aria-label="メインナビゲーション"><a href="/">ホーム</a><a class="nav-search" href="/facilities/">介護事業所を探す</a></nav></div></header>'''
FOOTER='''<footer class="footer"><div class="wrap"><div class="footer-grid"><div class="footer-intro"><a class="footer-brand" href="/">H3 Incover Portal</a><p class="footer-note">地域の介護情報を、必要な人へ。<br>ご利用については、各事業所へお気軽にお問い合わせください。</p><h2 class="footer-heading">H3 Incover Network</h2><div class="network-cards"><a href="https://h3incover.com/"><strong>H3 Incover 公式サイト</strong><span>事業紹介・制作実績</span></a><a href="https://info.h3incover.com/"><strong>H3 Incover INFO</strong><span>介護・Webの情報メディア</span></a><a href="/"><strong>H3 Incover Portal</strong><span>地域の介護事業所を探す</span></a><a href="https://h3incover.com/care/"><strong>介護WEB事業</strong><span>介護事業所向けホームページ制作</span></a></div></div><nav class="footer-nav" aria-label="サイト案内"><h2 class="footer-heading">サイト案内</h2><a href="/">ホーム</a><a href="/facilities/">介護事業所を探す</a><a href="https://h3incover.com/">お問い合わせ・事業案内</a></nav><nav class="footer-nav" aria-label="運営情報"><h2 class="footer-heading">運営・ご利用について</h2><a href="/privacy/">プライバシーポリシー</a><a href="/terms/">利用規約</a><a href="/about/">運営者情報</a><a href="https://info.h3incover.com/legal">特定商取引法に基づく表記</a></nav></div><p class="footer-note">掲載件数はサービスごとに数えています。</p><div class="copyright">© H3 Incover</div></div></footer>'''
def page(title,body,script=''):
    return f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{e(title)} | H3 Incover Portal</title><meta name="description" content="地域・サービス種別・キーワードから介護事業所を検索。住所や電話番号などの基本情報をご案内します。"><link rel="icon" href="/assets/favicon-h3.png"><link rel="stylesheet" href="/assets/site.css">{script}</head><body>{HEADER}<main id="main">{body}</main>{FOOTER}</body></html>'''
def write(path,text):
    p=OUT/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8')
def main(production=False):
    global OUT
    OUT=ROOT/('dist-production' if production else 'dist')
    DATA.parent.mkdir(parents=True,exist_ok=True)
    if not DATA.exists():
        with MASTER.open(encoding='utf-8-sig',newline='') as file:
            reader=csv.DictReader(file); fields=reader.fieldnames
            rows=[f for f in reader if f['city']=='福岡市' and f['ward']=='早良区' and f['isPublished']=='true']
        assert len(rows)==170
        with DATA.open('w',encoding='utf-8',newline='') as file:
            writer=csv.DictWriter(file,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    rows=list(csv.DictReader(DATA.open(encoding='utf-8',newline='')))
    rows=[f for f in rows if f['isPublished']=='true']
    assert rows and len({f['facilityId'] for f in rows})==len(rows) and len({f['slug'] for f in rows})==len(rows)
    import re
    assert all(re.fullmatch(r'[a-zA-Z0-9_-]+',f['slug']) for f in rows)
    # Delete only generated output, never source or original master.
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    asset_source=ROOT/'assets'
    shutil.copytree(asset_source,OUT/'assets')
    css=(OUT/'assets/site.css').read_text(encoding='utf-8').replace("url('/assets/hero.jpg')","url('hero.jpg')")
    css+='\nhtml{font-size:17px}body{font-size:1rem}.card h3{font-size:18px}.address{font-size:16px}.field label,.footer-note,.footer-nav,.breadcrumb{font-size:15px}.info-panel dt,.info-panel dd{font-size:17px}.button,input,select{font-size:17px}.legal-page p{margin:1em 0}.search-status:focus{outline:none}.footer{margin-top:30px}select{max-width:100%}.search-status{scroll-margin-top:24px}@media(max-width:700px){.header-inner{flex-wrap:wrap;padding-top:14px;padding-bottom:14px}.header nav{font-size:15px}.brand small{font-size:12px}.section-heading{flex-wrap:wrap}.section-heading>a{max-width:none;font-size:15px}.hero h1{font-size:2rem}.hero-copy{font-size:17px}.card-bottom,.service-card small{font-size:15px}}\n'
    (OUT/'assets/site.css').write_text(css,encoding='utf-8')
    shutil.copy2(ROOT/'search.js',OUT/'assets/search.js')
    types=sorted({f['type'] for f in rows}); areas=sorted({f['area'] for f in rows})
    region='福岡市早良区' if len(areas)==1 and areas[0]=='福岡市早良区' else '地域'
    services=''.join(f'<a class="service-card" href="/facilities/?type={quote(t)}"><span class="service-icon" aria-hidden="true">⌂</span><span><strong>{e(t)}</strong><small>サービスから事業所を探す</small></span><span class="service-count">{sum(f["type"]==t for f in rows)}<small>件</small></span></a>' for t in types)
    area_cards=''.join(f'<a class="area-card" href="/facilities/?area={quote(a)}"><strong>{e(a)}</strong><span>{sum(f["area"]==a for f in rows)}件の事業所</span></a>' for a in areas)
    body=f'''<section class="hero"><div class="wrap"><p class="hero-label">{e(region)}の介護事業所情報</p><h1>住み慣れた街で、<br>これからの安心を。</h1><p class="hero-copy">あなたやご家族に合った介護サービスを。<br>地域とサービスから、身近な事業所を探せます。</p><a class="button hero-button" href="/facilities/">介護事業所を探す</a><p class="hero-count"><strong>{len(rows)}</strong> 件掲載</p></div></section><div class="wrap home-search"><section class="search-panel"><h2>条件を選んで探す</h2>{form(rows)}</section></div><section class="wrap section"><div class="section-heading"><div><p class="eyebrow">SEARCH BY SERVICE</p><h2>サービス種別から探す</h2></div></div><div class="services">{services}</div></section><section class="area-section"><div class="wrap section area-inner"><div><p class="eyebrow">SEARCH BY AREA</p><h2>地域から探す</h2></div>{area_cards}</div></section><section class="wrap section"><div class="section-heading"><h2>掲載事業所のご紹介</h2><a href="/facilities/">すべて見る</a></div><div class="cards">{''.join(card(f) for f in rows[:3])}</div></section>'''
    write(Path('index.html'),page(region+'の介護事業所を探す',body))
    listing=f'''<div class="wrap section"><nav class="breadcrumb"><a href="/">ホーム</a><span>/</span>介護事業所を探す</nav><p class="eyebrow">FIND YOUR CARE</p><h1>介護事業所を探す</h1><p class="muted">地域・サービス種別・キーワードを組み合わせて検索できます。</p><section class="search-panel list-search">{form(rows)}<div class="filter-note"><span>複数のキーワードはスペースで区切って入力できます。</span><a href="/facilities/" id="clear-search">条件をクリア</a></div></section><div class="results-heading search-status" id="search-status" tabindex="-1" aria-live="polite"><h2>検索結果 <strong id="result-count">{len(rows)}</strong><span>件</span></h2><span class="muted" id="range">全件を表示</span></div><noscript><p>条件検索にはJavaScriptを有効にしてください。下の一覧から全事業所をご覧いただけます。</p></noscript><div class="cards" id="results">{''.join(card(f) for f in rows)}</div><div class="empty" id="empty" hidden><h2>条件に合う事業所が見つかりませんでした</h2><p>キーワードやサービス種別を変更してお試しください。</p></div><nav class="pagination" id="pages" aria-label="ページ切り替え"></nav></div>'''
    exposed=[{k:f[k] for k in ['name','slug','area','type','address','tel','companyName']} for f in rows]
    data=json.dumps(exposed,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    write(Path('facilities/index.html'),page('介護事業所を探す',listing+f'<script type="application/json" id="facility-data">{data}</script>','<script defer src="/assets/search.js"></script>'))
    for f in rows:
        items=''.join(f'<div><dt>{label}</dt><dd>{e(f[key] or "未掲載")}</dd></div>' for key,label in [('name','事業所名'),('type','サービス種別'),('officeNumber','事業所番号'),('companyName','運営法人'),('address','所在地'),('tel','電話番号'),('hours','営業時間'),('updatedAt','データ更新日')] if key not in ('companyName','hours') or f[key].strip())
        website=f['website']; site=f'<a href="{e(website)}" target="_blank" rel="noopener noreferrer">公式サイトを開く</a>' if urlparse(website).scheme in ['http','https'] and urlparse(website).netloc else '未掲載'
        site_row=f'<div><dt>公式サイト</dt><dd>{site}</dd></div>' if website.strip() else ''
        phone=re.sub(r'[^0-9+]','',f['tel']); phone_html=f'<a class="button phone" href="tel:{phone}">{e(f["tel"])}</a>' if phone else ''
        detail=f'''<div class="wrap section"><nav class="breadcrumb"><a href="/">ホーム</a><span>/</span><a href="/facilities/">介護事業所一覧</a></nav><div class="detail-heading"><span class="badge">{e(f['type'])}</span><p class="eyebrow muted">{e(f['area'])}</p><h1>{e(f['name'])}</h1><p class="muted">{e(f['address'])}</p></div><div class="detail-grid"><section class="info-panel"><h2>事業所の基本情報</h2><dl>{items}{site_row}</dl></section><aside><section class="contact-panel"><h2>お問い合わせ・アクセス</h2><p>サービス内容や利用条件、空き状況は事業所へ直接ご確認ください。</p>{phone_html}<a class="button secondary" href="https://www.google.com/maps/search/?api=1&amp;query={quote(f['address']+' '+f['name'])}" target="_blank" rel="noopener noreferrer">地図で所在地を確認</a></section><section class="source-note"><h2>掲載情報について</h2><p>当サイトでは、公開されている介護事業所情報をもとに掲載しています。</p><p>最新のサービス内容や利用条件、空き状況などについては、各事業所へ直接お問い合わせください。</p></section></aside></div><div class="back-links"><a class="button secondary" href="/facilities/?area={quote(f['area'])}&amp;type={quote(f['type'])}">同じ地域・サービスから探す</a><a href="/facilities/">事業所一覧に戻る</a></div></div>'''
        write(Path('facilities')/f['slug']/'index.html',page(f['name'],detail))
    legal={'privacy':('プライバシーポリシー','本サイトの施設検索はお使いのブラウザ内で行います。検索のために氏名やメールアドレスの入力を求めることはありません。','サーバーでは運用・不正アクセス防止のためアクセスログが記録される場合があります。外部リンク先での情報の取り扱いは、各サイトの方針をご確認ください。'), 'terms':('利用規約','掲載情報は介護事業所を探す際の参考としてご利用ください。サービス内容や利用条件、空き状況については各事業所へ直接お問い合わせください。','掲載内容の訂正などはH3 Incover公式サイトの窓口へご連絡ください。'), 'about':('運営者情報','H3 Incover Portalは、地域の介護事業所情報を探しやすく届けるポータルサイトです。','運営：H3 Incover。事業案内・お問い合わせは公式サイトをご覧ください。')}
    for slug,(title,*paras) in legal.items():write(Path(slug)/'index.html',page(title,'<div class="wrap section legal-page"><article class="info-panel"><h1>'+title+'</h1>'+''.join('<p>'+e(p)+'</p>' for p in paras)+'<p><a href="https://h3incover.com/">H3 Incover公式サイト</a></p></article></div>'))
    write(Path('404.html'),page('ページが見つかりません','<div class="wrap section empty"><h1>ページが見つかりません</h1><p>事業所一覧からお探しください。</p><a class="button" href="/facilities/">介護事業所を探す</a></div>'))
    # ConoHa manages directory authentication. Never package/overwrite its .htaccess.
    if production:
        for p in OUT.rglob('*.html'):
            if p.name != '404.html':
                p.write_bytes(p.read_bytes().replace(b'<meta name="robots" content="noindex,nofollow">',b''))
    write(Path('robots.txt'),'User-agent: *\n'+('Allow: /\n' if production else 'Disallow: /\n'))
    with zipfile.ZipFile(ROOT/('portal-site-production.zip' if production else 'portal-site.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(OUT))
    print(f'Built {len(rows)} facilities; {len(list(OUT.rglob("*.html")))} HTML pages. ZIP ready.')
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--production',action='store_true',help='Build public ZIP; preserve preview ZIP')
    main(parser.parse_args().production)
