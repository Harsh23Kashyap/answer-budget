"""Check every browser case against the retained first scientific result."""
import gzip
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
study=json.loads(gzip.decompress((ROOT/'results/study.json.gz').read_bytes()))
index=json.loads((ROOT/'dist/data/index.json').read_text())
assert len(index)==len(study['cases'])==1973
original={(c['split'],c['id']):c for c in study['cases']}
rows={}
for r in study['rows']:
    rows.setdefault((r['split'],r['id']),[]).append(r)
seen=set()
for file in sorted({i['chunk'] for i in index}):
    for c in json.loads((ROOT/'dist'/file).read_text()):
        key=(c['split'],c['id'])
        assert key not in seen
        seen.add(key)
        assert c['rows']==rows[key]
        for field in ('id','split','question','groups','candidates','pool_covered'):
            assert c[field]==original[key][field],(key,field)
overview=json.loads((ROOT/'dist/data/overview.json').read_text())
assert overview['summaries']==study['summaries'] and overview['primary']==study['primary']
assert seen==set(original)
print('All 1,973 cases and 55,244 comparisons match the first result')

for item in index:
    selected=rows[(item['split'],item['id'])]
    a=next(r for r in selected if r['method']=='native_answer_first' and r['budget']==3)
    b=next(r for r in selected if r['method']=='deduplicated_answer_first' and r['budget']==3)
    assert item['duplicates']==(a['repeated_slots']>0)
    assert item['gain']==(b['recall']>a['recall'])
print('All outcome-filter flags match saved three-slot rows')

from html.parser import HTMLParser
class Opening(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=[]
    def handle_starttag(self,tag,attributes):
        attributes=dict(attributes)
        if 'data-passage-id' in attributes:self.ids.append(attributes['data-passage-id'])
opening=Opening();opening.feed((ROOT/'dist/index.html').read_text())
expected=next(r for r in overview['example']['rows'] if r['method']=='native_answer_first' and r['budget']==3)
assert opening.ids==expected['selected']
print('Initial HTML passage slots match the declared saved example')

repeated_groups=0
for c in study['cases']:
    by_id={}
    for d in c['candidates']:
        if d['id'] in by_id:
            previous=by_id[d['id']]
            assert all(d[k]==previous[k] for k in ['title','text_sha256','covers','token_count'])
            repeated_groups+=1
        else:by_id[d['id']]=d
print(f'Passage IDs resolve to identical content across {repeated_groups} repeated publisher positions')
