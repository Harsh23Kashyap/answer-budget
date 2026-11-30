"""Build a local retriever input from a source-bound browser selection manifest."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {'schema','study_sha256','input_sha256','split','id','budget','method','selected_ids','oracle_annotation_access'}
ORACLES = {'oracle_rank','native_answer_first','deduplicated_answer_first','marginal_coverage_oracle','manual'}
METHODS = ORACLES | {'rank_first','title_diverse','lexical_mmr'}


def build_context(manifest, root=ROOT):
    if type(manifest) is not dict or set(manifest) != FIELDS or manifest['schema'] != 'answer-budget-context-v1':
        raise ValueError('Unexpected context-manifest schema or fields')
    if manifest['split'] not in ['dev','test'] or type(manifest['id']) is not str or not manifest['id']:
        raise ValueError('Unknown split or query identity')
    if type(manifest['budget']) is not int or manifest['budget'] not in [1,3,6,12]:
        raise ValueError('Budget must be one of the four measured document limits')
    method = manifest['method']
    ids = manifest['selected_ids']
    if type(method) is not str or method not in METHODS or type(ids) is not list or len(ids) > manifest['budget'] or not all(type(i) is str and i for i in ids):
        raise ValueError('Invalid policy, passage IDs or occupied-slot count')
    if type(manifest['oracle_annotation_access']) is not bool or manifest['oracle_annotation_access'] != (method in ORACLES):
        raise ValueError('Gold-label access declaration does not match this mode')
    raw = (root/'results/study.json.gz').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    validated = json.loads((root/'results/validation.json').read_text())
    if not validated['passed'] or validated['study_sha256'] != digest or manifest['study_sha256'] != digest:
        raise ValueError('Study identity differs from the validated first result')
    study = json.loads(gzip.decompress(raw))
    asset = next(a for a in json.loads((root/'data/input-manifest.json').read_text())['files'] if a['split']==manifest['split'])
    if manifest['input_sha256'] != asset['sha256']:
        raise ValueError('Input identity does not match the pinned released pool')
    if method == 'manual':
        if len(set(ids)) != len(ids):
            raise ValueError('Manual previews must select distinct IDs')
    else:
        row = next((r for r in study['rows'] if (r['split'],r['id'],r['method'],r['budget']) == (manifest['split'],manifest['id'],method,manifest['budget'])),None)
        if row is None or row['selected'] != ids:
            raise ValueError('Preset selection differs from the saved scientific record')
    source = root/f"sources/qampari_bm25_{manifest['split']}.jsonl.gz"
    if hashlib.sha256(source.read_bytes()).hexdigest() != asset['sha256']:
        raise ValueError('Cached input hash differs; fetch the pinned asset again')
    case = None
    with gzip.open(source,'rt') as stream:
        for line in stream:
            row = json.loads(line)
            if str(row['id']) == manifest['id']:
                case = row
                break
    if case is None:
        raise ValueError('Query is not present in the pinned pool')
    by_id = {}
    for doc in case['ctxs'][:100]:
        by_id.setdefault(str(doc['id']),doc)
    if any(identifier not in by_id for identifier in ids):
        raise ValueError('Selected passage is outside the fixed top-100 pool')
    selected = [by_id[i] for i in ids]
    question = 'Question: '+case['question']
    if selected:
        question += '\n\nDocuments: '+'\n'.join(d['title']+' '+d['text'] for d in selected)
    payload = [{'question':question,'input':question,'id':manifest['id'],'answers':[], 'ctxs':[],'input_negative_ctxs':[]}]
    provenance = {**manifest,'output_scope':'RVR-compatible input formatting only; no downstream retrieval/model inference executed',
                  'selected_text_sha256':[hashlib.sha256(d['text'].encode()).hexdigest() for d in selected],
                  'payload_sha256':hashlib.sha256(json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),
                  'manual_preview_excluded_from_study':method=='manual'}
    return payload,provenance


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('--out',type=Path,default=Path('retriever-context.json'))
    args=parser.parse_args()
    payload,provenance=build_context(json.loads(args.manifest.read_text()))
    args.out.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
    receipt=args.out.with_name(args.out.stem+'.provenance.json')
    receipt.write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n')
    print(f'Wrote {args.out} and {receipt}; no retrieval or model executed')
