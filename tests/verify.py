"""Local HTTP checks and exact, read-only master-to-copy comparison."""
import collections
import csv
import hashlib
import html
import json
import pathlib
import os
import re
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = 'http://127.0.0.1:8088'
checks = []

def get(path, status=200):
    try:
        response = urllib.request.urlopen(BASE + path)
    except urllib.error.HTTPError as error:
        response = error
    assert response.status == status, (path, response.status, status)
    body = response.read().decode('utf-8')
    assert 'Fatal error' not in body and 'Warning:' not in body, path
    return body

def count(params):
    body = get('/facilities?' + urllib.parse.urlencode(params))
    return int(re.search(r'id="result-count">(\d+)', body)[1]), body

rows = list(csv.DictReader((ROOT/'data/facilities.csv').open(encoding='utf-8', newline='')))
master_path = pathlib.Path(os.environ['PORTAL_MASTER_CSV']) if 'PORTAL_MASTER_CSV' in os.environ else None
if master_path:
    raw = master_path.read_bytes()
    provenance = json.loads((ROOT/'data/provenance.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(raw).hexdigest() == provenance['source_sha256']
    master = list(csv.DictReader(master_path.open(encoding='utf-8', newline='')))
    expected = [r for r in master if r['prefecture']=='福岡県' and r['city']=='福岡市' and r['ward']=='早良区']
    assert rows == expected
    checks.append('Exact comparison with original master passed; hash unchanged')
assert len(rows) == 170
assert len({r['facilityId'] for r in rows}) == len(rows)
assert len({r['slug'] for r in rows}) == len(rows)
assert all(r['isPublished'] == 'true' for r in rows)
checks.append('170 records; ID/slug unique; UTF-8 and publication values valid')
home = get('/')
assert 'H3 Incover Portal' in home and '<strong>170</strong>' in home
assert 'action="/facilities"' in home
assert count({})[0] == 170
for kind, expected_count in collections.Counter(r['type'] for r in rows).items():
    assert count({'type':kind})[0] == expected_count
assert count({'area':'福岡市早良区','type':'訪問介護'})[0] == 69
assert count({'city':'福岡市','ward':'早良区'})[0] == 170
assert count({'area':'未掲載地域'})[0] == 0
assert count({'q':rows[0]['name']})[0] >= 1
assert count({'q':'昭代 訪問介護'})[0] == sum('昭代' in r['address'] and r['type']=='訪問介護' for r in rows)
for q in ['存在しない事業所XYZ','%', '_', "' OR 1=1 --"]:
    assert count({'q':q})[0] == 0
_, escaped = count({'q':'<script>alert(1)</script>'})
assert '<script>' not in escaped and '&lt;script&gt;' in escaped
checks.append('Home, area/type/keyword/combined searches, multiword search, empty result, SQL/XSS inputs')
seen = set()
for page in range(1,16):
    _, body = count({'page':page})
    slugs = set(re.findall(r'href="/facilities/(facility-[0-9]+)"', body))
    assert not (seen & slugs)
    seen |= slugs
assert seen == {r['slug'] for r in rows}
_, filtered = count({'type':'訪問介護','q':'早良区','page':2})
assert 'type=' in filtered and 'q=' in filtered and 'page=3' in filtered
assert count({'page':-1})[0] == 170
assert '170件を表示' in count({'page':999999})[1]
checks.append('All 15 pages cover exactly 170 records with no overlap; filters persist; page bounds safe')
for row in rows:
    body = get('/facilities/' + row['slug'])
    assert html.escape(row['name'], quote=True) in body
    assert row['facilityId'] not in body and row['officeNumber'] in body
    assert html.escape(row['address'], quote=True) in body
    assert row['tel'] in body
assert get('/facilities/' + rows[0]['slug'] + '/')
for path in ['/not-found','/facilities/unknown','/data/facilities.csv','/config.local.php','/storage/portal.sqlite','/.git/config','/scripts/import.php']:
    get(path,404)
get('/facilities?q%5B%5D=x',400)
get('/assets/site.css')
checks.append('All 170 detail pages, trailing slash, missing pages, private-file protection and invalid parameter handling')
result = {'passed':True, 'checks':checks, 'published_rows':len(rows), 'service_counts':dict(collections.Counter(r['type'] for r in rows))}
(ROOT/'tests/output').mkdir(exist_ok=True)
(ROOT/'tests/output/verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
