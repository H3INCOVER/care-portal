from pathlib import Path
import json, hashlib, zipfile, re, csv

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent / 'h3-portal-static'
baseline = json.loads((OUT / 'baseline.json').read_text(encoding='utf-8'))
sha = lambda b: hashlib.sha256(b).hexdigest()
for path, digest in baseline['sources'].items():
    assert sha(Path(path).read_bytes()) == digest, path
cats = json.loads((ROOT / 'service-categories.json').read_text(encoding='utf-8'))
rows = list(csv.DictReader((ROOT / 'data/facilities.csv').open(encoding='utf-8', newline='')))
assert len(rows) == 1865
types = [t for values in cats.values() for t in values]
assert len(types) == len(set(types)) == 36 and set(types) == {r['type'] for r in rows}
counts = {c: sum(r['type'] in values for r in rows) for c, values in cats.items()}
assert counts == {'訪問サービス':668, '通所サービス':489, '居宅介護支援':514, '入居施設':118, '短期入所':28, '福祉用具':30, 'その他のサービス':18}
with zipfile.ZipFile(ROOT / 'portal-site.zip') as pre, zipfile.ZipFile(ROOT / 'portal-site-production.zip') as prod:
    assert pre.testzip() is None and prod.testzip() is None
    assert set(pre.namelist()) == set(prod.namelist()) == set(baseline['hashes'])
    changed = [n for n, h in baseline['hashes'].items() if sha(prod.read(n)) != h]
    assert set(changed) == {'index.html', 'facilities/index.html', 'assets/search.js', 'assets/site.css'}, changed
    for n in prod.namelist():
        a, b = pre.read(n), prod.read(n)
        assert a == (ROOT / 'dist' / n).read_bytes() and b == (ROOT / 'dist-production' / n).read_bytes()
        if n == 'robots.txt':
            assert a.decode().splitlines() == ['User-agent: *', 'Disallow: /']
            assert b.decode().splitlines() == ['User-agent: *', 'Allow: /']
        elif n.endswith('.html') and n != '404.html':
            assert a.replace(b'<meta name="robots" content="noindex,nofollow">', b'') == b and b'noindex' not in b
        else:
            assert a == b
    assert prod.read('assets/search.js') == (ROOT / 'search.js').read_bytes()
    assert len([n for n in prod.namelist() if n.endswith('.html')]) == 1871
    home = prod.read('index.html').decode('utf-8')
    listing = prod.read('facilities/index.html').decode('utf-8')
    assert re.search(r'<section class="area-section">.*?</section>', home).group(0) == baseline['region_section']
    cards = re.findall(r'<a class="service-card".*?<strong>(.*?)</strong>.*?class="service-count">(\d+)', home)
    assert cards == [(c, str(n)) for c, n in counts.items()]
    assert 'id="category"' in home and 'id="type"' not in home
    assert 'id="category"' in listing and 'id="type"' in listing
    for page in [home, listing]:
        settings = json.loads(re.search(r'id="region-data">(.*?)</script>', page).group(1))
        assert settings['services'] == cats
    data = json.loads(re.search(r'id="facility-data">(.*?)</script>', listing).group(1))
    assert data == [{k:r[k] for k in ['name','slug','area','city','ward','type','address','tel','companyName']} for r in rows]
report = {
    'result':'PASS', 'total':1865, 'category_counts':counts, 'official_types':36,
    'master_and_extracted_csv_unchanged':True, 'all_1865_detail_pages_unchanged':True,
    'region_cards_unchanged':True, 'changed_archive_files':changed, 'html_pages_per_zip':1871,
    'approved_classifications':{'小規模多機能型居宅介護':'その他のサービス','介護予防支援事業所':'居宅介護支援','指定介護予防支援事業所':'居宅介護支援','地域包括支援センター':'その他のサービス'},
    'browser_verification':False, 'deployment':False,
    'zip_sha256':{n:sha((ROOT/n).read_bytes()) for n in ['portal-site.zip','portal-site-production.zip']},
}
(OUT / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))
