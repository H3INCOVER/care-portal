"""Extract an exact regional subset without modifying the source or overwriting files."""
import argparse
import csv
import pathlib

parser = argparse.ArgumentParser()
parser.add_argument('source', type=pathlib.Path)
parser.add_argument('output', type=pathlib.Path)
parser.add_argument('--prefecture', required=True)
parser.add_argument('--city', required=True)
parser.add_argument('--ward', default='')
args = parser.parse_args()
with args.source.open(encoding='utf-8',newline='') as f:
    reader = csv.DictReader(f)
    fields = reader.fieldnames
    rows = [r for r in reader if r['prefecture']==args.prefecture and r['city']==args.city and (not args.ward or r['ward']==args.ward)]
if not rows:
    raise SystemExit('No matching records. No output written.')
with args.output.open('x',encoding='utf-8',newline='') as f:
    writer = csv.DictWriter(f,fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
print(f'{len(rows)} records extracted; IDs, slugs, fields and publication values preserved.')
