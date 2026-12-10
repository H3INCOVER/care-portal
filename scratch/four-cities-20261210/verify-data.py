from pathlib import Path
import csv, io, json, hashlib, zipfile, re, collections, html

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent / 'h3-portal-static'
MASTER = ROOT.parents[1] / 'data/facilities.csv'
base = json.loads((OUT / 'baseline.json').read_text(encoding='utf-8'))
sha = lambda b: hashlib.sha256(b).hexdigest()
assert sha(MASTER.read_bytes()) == base['master_sha256']
with MASTER.open(encoding='utf-8', newline='') as f:
    reader = csv.DictReader(f)
    fields, master = reader.fieldnames, list(reader)
raw = (ROOT / 'data/facilities.csv').read_bytes()
assert not raw.startswith(b'\xef\xbb\xbf')
table = list(csv.reader(io.StringIO(raw.decode('utf-8'), newline=''), strict=True))
assert table[0] == fields and all(len(r) == 24 for r in table)
rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8'), newline='')))
assert len(rows) == len(master) == 3040 and rows[:1865] == base['existing_rows']
assert collections.Counter(r['city'] for r in rows[1865:]) == base['additions']
lookup = {r['facilityId']: r for r in master}
assert set(lookup) == {r['facilityId'] for r in rows}
assert all(r == lookup[r['facilityId']] for r in rows[1865:])
assert all(len({r[k] for r in rows}) == 3040 for k in ['facilityId', 'slug'])
assert all(r['isPublished'] == 'true' and all(r[k] for k in ['name', 'slug', 'city', 'type', 'address']) for r in rows)
changes = collections.Counter(k for r in rows for k in fields if r[k] != lookup[r['facilityId']][k])
assert changes == {'ward':116, 'area':70}
cats = json.loads((ROOT / 'service-categories.json').read_text(encoding='utf-8'))
types = [t for values in cats.values() for t in values]
assert len(types) == len(set(types)) == 38 and set(types) == {r['type'] for r in rows}
assert '看護小規模多機能型居宅介護' in cats['その他のサービス']
assert '看護小規模多機能型居宅介護（複合型サービス）' in cats['その他のサービス']
city_order = ['朝倉市','糸島市','大野城市','小郡市','春日市','北九州市','久留米市','古賀市','太宰府市','筑紫野市','那珂川市','福岡市']
with zipfile.ZipFile(ROOT / 'portal-site.zip') as preview, zipfile.ZipFile(ROOT / 'portal-site-production.zip') as prod:
    assert preview.testzip() is None and prod.testzip() is None
    assert set(preview.namelist()) == set(prod.namelist())
    assert len([n for n in prod.namelist() if n.endswith('.html')]) == 3046
    assert not any(n.endswith('.htaccess') for n in prod.namelist())
    for n in prod.namelist():
        a, b = preview.read(n), prod.read(n)
        assert a == (ROOT / 'dist' / n).read_bytes() and b == (ROOT / 'dist-production' / n).read_bytes()
        if n == 'robots.txt':
            assert a.decode().splitlines() == ['User-agent: *', 'Disallow: /']
            assert b.decode().splitlines() == ['User-agent: *', 'Allow: /']
        elif n.endswith('.html') and n != '404.html':
            assert a.replace(b'<meta name="robots" content="noindex,nofollow">', b'') == b and b'noindex' not in b
        else:
            assert a == b
    for n, digest in base['unchanged_assets'].items():
        assert sha(prod.read(n)) == digest, n
    for r in rows:
        content = prod.read('facilities/' + r['slug'] + '/index.html')
        text = content.decode('utf-8')
        assert '<h1>' + html.escape(r['name'], quote=True) + '</h1>' in text
        assert html.escape(r['type'], quote=True) in text and html.escape(r['address'], quote=True) in text
        if r['slug'] in base['detail_hashes']:
            assert sha(content) == base['detail_hashes'][r['slug']]
    home = prod.read('index.html').decode('utf-8')
    listing = prod.read('facilities/index.html').decode('utf-8')
    section = re.search(r'<section class="area-section">(.*?)</section>', home).group(1)
    assert re.findall(r'<strong>(.*?)</strong>', section) == city_order
    assert '<strong>3040</strong>' in home
    for city in city_order:
        assert f'<strong>{city}</strong><span>{sum(r["city"] == city for r in rows)}件の事業所</span>' in section
    for page in [home, listing]:
        options = re.search(r'<select id="city".*?</select>', page).group(0)
        assert re.findall(r'<option value="[^"]+">(.*?)</option>', options) == city_order
        region = json.loads(re.search(r'id="region-data">(.*?)</script>', page).group(1))
        assert region['wards']['北九州市'] == ['小倉北区','小倉南区','戸畑区','門司区','八幡西区','八幡東区','若松区']
        assert region['services'] == cats
    counts = {c:sum(r['type'] in ts for r in rows) for c,ts in cats.items()}
    assert sum(counts.values()) == 3040
    cards = re.findall(r'<a class="service-card".*?<strong>(.*?)</strong>.*?class="service-count">(\d+)', home)
    assert cards == [(c,str(n)) for c,n in counts.items()]
    data = json.loads(re.search(r'id="facility-data">(.*?)</script>', listing).group(1))
    assert data == [{k:r[k] for k in ['name','slug','area','city','ward','type','address','tel','companyName']} for r in rows]

report = {
    'status':'4市追加・承認済み分類追加・生成物検証完了。画面確認・配備は未実施。',
    'additions':base['additions'], 'added':1175, 'existing':1865, 'total':3040, 'html_pages_per_zip':3046,
    'existing_data_and_detail_html_unchanged':True, 'master_unchanged':True,
    'approved_master_differences_preserved':dict(changes), 'duplicate_id_slug':False,
    'added_records_exactly_match_master':True, 'css_js_images_unchanged':True,
    'category_counts':counts, 'official_types':38,
    'approved_new_types':{'看護小規模多機能型居宅介護':'その他のサービス','看護小規模多機能型居宅介護（複合型サービス）':'その他のサービス'},
    'city_order':city_order, 'kitakyushu_ward_counts':dict(collections.Counter(r['ward'] for r in rows if r['city']=='北九州市')),
    'notes':'小郡市2件の市名省略住所は元のまま。異種サービス間の共通事業所番号118組を保持。外部照合・補完・統合なし。',
    'zip_sha256':{n:sha((ROOT / n).read_bytes()) for n in ['portal-site.zip','portal-site-production.zip']},
}
(OUT / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
audit = json.loads((OUT / 'audit.json').read_text(encoding='utf-8'))
audit['status'] = report['status']
audit['approved_new_types'] = report['approved_new_types']
audit['unmapped_types_at_initial_check'] = audit.pop('unmapped_types') if 'unmapped_types' in audit else audit['unmapped_types_at_initial_check']
(OUT / 'audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))
