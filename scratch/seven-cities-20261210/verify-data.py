from pathlib import Path
import csv, io, json, hashlib, zipfile, re, collections, html

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent / 'h3-portal-static'
MASTER = ROOT.parents[1] / 'data/facilities.csv'
baseline = json.loads((OUT / 'baseline.json').read_text(encoding='utf-8'))
sha = lambda b: hashlib.sha256(b).hexdigest()
assert sha(MASTER.read_bytes()) == baseline['master_sha256']
with MASTER.open(encoding='utf-8', newline='') as f:
    reader = csv.DictReader(f)
    fields = reader.fieldnames
    masterrows = list(reader)
raw = (ROOT / 'data/facilities.csv').read_bytes()
assert not raw.startswith(b'\xef\xbb\xbf')
table = list(csv.reader(io.StringIO(raw.decode('utf-8'), newline=''), strict=True))
assert table[0] == fields and all(len(r) == 24 for r in table)
rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8'), newline='')))
assert len(rows) == 1865 and rows[:1117] == baseline['existing_rows']
lookup = {r['facilityId']: r for r in masterrows}
assert all(r == lookup[r['facilityId']] for r in rows[1117:])
assert all(len({r[k] for r in rows}) == 1865 for k in ['facilityId', 'slug'])
assert all(r['isPublished'] == 'true' and all(r[k] for k in ['name', 'slug', 'city', 'type', 'address']) for r in rows)
assert all(not r['ward'] for r in rows[1117:])
assert collections.Counter(r['city'] for r in rows[1117:]) == baseline['additional_counts']
changes = collections.Counter(k for r in rows for k in fields if r[k] != lookup[r['facilityId']][k])
assert changes == {'ward': 116, 'area': 70}
order = ['糸島市', '大野城市', '春日市', '古賀市', '太宰府市', '筑紫野市', '那珂川市', '福岡市']
with zipfile.ZipFile(ROOT / 'portal-site.zip') as preview, zipfile.ZipFile(ROOT / 'portal-site-production.zip') as prod:
    assert preview.testzip() is None and prod.testzip() is None
    assert set(preview.namelist()) == set(prod.namelist())
    assert len([n for n in prod.namelist() if n.endswith('.html')]) == 1871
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
    for r in rows:
        content = prod.read('facilities/' + r['slug'] + '/index.html')
        assert '<h1>' + html.escape(r['name'], quote=True) + '</h1>' in content.decode('utf-8')
        if r['slug'] in baseline['detail_hashes']:
            assert sha(content) == baseline['detail_hashes'][r['slug']]
        if not r['tel']:
            assert '未掲載' in content.decode('utf-8') and b'href="tel:' not in content
        if not r['officeNumber']:
            assert '<dt>事業所番号</dt><dd>未掲載</dd>' in content.decode('utf-8')
    home = prod.read('index.html').decode('utf-8')
    listing = prod.read('facilities/index.html').decode('utf-8')
    section = re.search(r'<section class="area-section">(.*?)</section>', home).group(1)
    assert re.findall(r'<strong>(.*?)</strong>', section) == order
    for city in order:
        assert f'<strong>{city}</strong><span>{sum(r["city"] == city for r in rows)}件の事業所</span>' in section
    for page in [home, listing]:
        options = re.search(r'<select id="city".*?</select>', page).group(0)
        assert re.findall(r'<option value="[^"]+">(.*?)</option>', options) == order
        assert 'id="ward"' in page and '<script defer src="/assets/search.js"></script>' in page
    for t, n in collections.Counter(r['type'] for r in rows).items():
        assert f'<strong>{html.escape(t, quote=True)}</strong><small>サービスから事業所を探す</small></span><span class="service-count">{n}' in home
    data = json.loads(re.search(r'id="facility-data">(.*?)</script>', listing).group(1))
    assert data == [{k: r[k] for k in ['name', 'slug', 'area', 'city', 'ward', 'type', 'address', 'tel', 'companyName']} for r in rows]
    css = prod.read('assets/site.css').decode('utf-8')
    assert '.area-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px}' in css
    assert '@media(max-width:1000px){.area-grid{grid-template-columns:repeat(2,minmax(0,1fr))}' in css
    assert '.area-grid{grid-template-columns:minmax(0,1fr)}' in css

report = {
    'status': '生成・静的整合性検証成功。ブラウザでの画面確認と配備は未実施。',
    'additional_counts': baseline['additional_counts'], 'added': 748, 'existing': 1117, 'total': 1865,
    'html_pages_per_zip': 1871, 'master_unchanged': True, 'existing_data_and_detail_html_unchanged': True,
    'only_master_differences': dict(changes), 'service_type_count': len({r['type'] for r in rows}),
    'duplicate_id_slug': False, 'shared_office_number_groups': len(baseline['office_number_shared_between_service_types']),
    'office_number_note': '正式マスターにある異なるサービス種別間の共通番号61組を保持。外部照合は行わず、統合・削除・補完なし。',
    'missing_office_number_ids': [r['facilityId'] for r in rows if not r['officeNumber']],
    'missing_tel_ids': baseline['missing_tel'], 'address_without_city_ids': baseline['city_omitted_in_address'],
    'data_note': 'areaは市町村名を含む町名と町名のみの形式が混在。元情報を維持し、UI分類にはcity/wardを使用。電話空欄4件、事業所番号空欄14件、住所の市名省略17件は正式マスターのまま。',
    'zip_sha256': {n: sha((ROOT / n).read_bytes()) for n in ['portal-site.zip', 'portal-site-production.zip']},
}
(OUT / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))
