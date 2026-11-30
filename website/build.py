"""Publish small case chunks without redistributing passage text."""
import gzip
import html
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist'

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':'))+'\n')

def build():
    raw = (ROOT/'results/study.json.gz').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    validation = json.loads((ROOT/'results/validation.json').read_text())
    reproduction = json.loads((ROOT/'results/reproduction.json').read_text())
    assert validation['passed'] and validation['study_sha256'] == digest
    assert reproduction['passed'] and reproduction['first_sha256'] == digest
    study = json.loads(gzip.decompress(raw))
    rows = {}
    for row in study['rows']:
        rows.setdefault((row['split'], row['id']), []).append(row)
    cases = []
    for case in study['cases']:
        cases.append({key:case[key] for key in ('id','split','question','groups','candidates','pool_covered')} | {'rows':rows[(case['split'],case['id'])]})
    examples = [c for c in cases if c['split']=='test' and any(r['method']=='native_answer_first' and r['budget']==3 and r['repeated_slots'] for r in c['rows']) and next(r['recall'] for r in c['rows'] if r['method']=='deduplicated_answer_first' and r['budget']==3)>next(r['recall'] for r in c['rows'] if r['method']=='native_answer_first' and r['budget']==3)]
    example = min(examples, key=lambda c:hashlib.sha256(c['id'].encode()).hexdigest())
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for name in ('index.html','style.css','app.js'):
        if (ROOT/'website'/name).exists():
            shutil.copy2(ROOT/'website'/name, OUT/name)
    page = (OUT/'index.html').read_text().replace('<!--EDITOR-->', (ROOT/'website/editor.html').read_text())
    row = next(r for r in example['rows'] if r['method']=='native_answer_first' and r['budget']==3)
    seen, slots = set(), []
    for n,identifier in enumerate(row['selected']):
        doc = next(d for d in example['candidates'] if d['id']==identifier)
        duplicate = identifier in seen
        seen.add(identifier)
        slots.append(f'<div class="slot{ " duplicate" if duplicate else ""}" data-passage-id="{html.escape(identifier,quote=True)}"><span class="small">Slot {n+1} · {"repeated passage · " if duplicate else ""}rank {doc["rank"]+1}</span><p>{html.escape(doc["title"])}</p><span class="small">{len(doc["covers"])} matched groups · {doc["token_count"]} passage-text tokens</span></div>')
    page = page.replace('Loading the saved example…', ''.join(slots))
    (OUT/'index.html').write_text(page)
    (OUT/'404.html').write_text((ROOT/'website/404.html').read_text())
    (OUT/'.nojekyll').touch()
    shutil.copytree(ROOT/'website/fonts', OUT/'fonts')
    index = []
    for start in range(0,len(cases),10):
        chunk = cases[start:start+10]
        path = f'data/cases-{start//10:03d}.json'
        write(OUT/path,chunk)
        for case in chunk:
            native = next(r for r in case['rows'] if r['method']=='native_answer_first' and r['budget']==3)
            dedup = next(r for r in case['rows'] if r['method']=='deduplicated_answer_first' and r['budget']==3)
            index.append({k:case[k] for k in ('id','split','question')} | {'chunk':path, 'duplicates':native['repeated_slots']>0, 'gain':dedup['recall']>native['recall']})
    inputs = json.loads((ROOT/'data/input-manifest.json').read_text())
    write(OUT/'data/index.json', index)
    write(OUT/'data/overview.json', {'study_sha256':digest,'inputs':{a['split']:a['sha256'] for a in inputs['files']},'primary':study['primary'],'summaries':study['summaries'],'example':example,'example_selection':'Post-run illustration: smallest SHA-256 query ID among test cases where duplicate slots occur and deduplication improves recall. Not a representative sample.'})
    print(f'Built {len(cases)} cases, {len(study["rows"])} saved comparisons in {(len(cases)+9)//10} lazy chunks')

if __name__=='__main__':
    build()
