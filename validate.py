import argparse
import gzip
import hashlib
import json
import math
import random
import unicodedata
from pathlib import Path
import regex

ROOT = Path(__file__).resolve().parent
PATTERN = regex.compile(r'([\p{L}\p{N}\p{M}]+)|([^\p{Z}\p{C}])')


def token_list(text):
    return [m.group().lower() for m in PATTERN.finditer(unicodedata.normalize('NFD', text))]


def found(aliases, document):
    for alias in aliases:
        query = token_list(alias)
        if query and any(document[offset:offset + len(query)] == query for offset in range(len(document) - len(query) + 1)):
            return True
    return False


def intervals(values):
    randomizer = random.Random(20261130)
    count = len(values)
    draws = []
    for _ in range(10000):
        draws.append(sum(values[randomizer.randrange(count)] for _ in range(count)) / count)
    draws.sort()
    return {'mean': sum(values) / count, 'low': draws[249], 'high': draws[9749], 'trials': 10000,
            'seed': 20261130, 'unit': 'query', 'percentile_indices': [249, 9749]}


def check(path):
    raw = path.read_bytes()
    result = json.loads(gzip.decompress(raw))
    manifest = json.loads((ROOT / 'data/input-manifest.json').read_text())
    assert result['input_manifest_sha256'] == hashlib.sha256((ROOT / 'data/input-manifest.json').read_bytes()).hexdigest()
    rows = {(r['split'], r['id'], r['method'], r['budget']): r for r in result['rows']}
    cases = {(c['split'], c['id']): c for c in result['cases']}
    assert len(rows) == len(result['rows']) == 1973 * 7 * 4
    assert len(cases) == len(result['cases']) == 1973
    native_inputs = []
    adaptations = {}
    for asset in manifest['files']:
        split = asset['split']
        filename = ROOT / f'sources/qampari_bm25_{split}.jsonl.gz'
        assert hashlib.sha256(filename.read_bytes()).hexdigest() == asset['sha256']
        count, removed = 0, 0
        routes = {}
        with gzip.open(filename, 'rb') as stream:
            for line in stream:
                source = json.loads(line)
                case = cases[split, str(source['id'])]
                assert case['raw_line_sha256'] == hashlib.sha256(line).hexdigest()
                assert case['question'] == source['question']
                groups, adapters = [], []
                def normalized_key(text):
                    return ''.join(c for c in unicodedata.normalize('NFD', text).casefold() if c.isalnum())
                for answer in source['answers']:
                    mapping = source['ans_mappings']
                    options = [k for k in mapping if normalized_key(k) == normalized_key(answer)]
                    key = answer if answer in mapping else options[0] if len(options) == 1 else None
                    aliases = mapping[key] if key is not None else []
                    if isinstance(aliases, str):
                        aliases = [aliases]
                    candidates = aliases + ([key] if key is not None else []) + [answer]
                    group = list(dict.fromkeys(a for a in candidates if a.strip()))
                    route = 'exact' if answer in mapping else 'unique_normalized' if key is not None else 'canonical_only'
                    adapters.append({'canonical': answer, 'mapping_key': key, 'route': route,
                                     'retained': bool(group), 'group_index': len(groups) if group else None})
                    routes[route] = routes.get(route, 0) + 1
                    if group:
                        groups.append(group)
                    else:
                        removed += 1
                assert groups == case['groups'] and adapters == case['group_adapter']
                assert len(case['candidates']) == 100 and case['publisher_context_count'] == len(source['ctxs'])
                pool = []
                for rank, document in enumerate(source['ctxs'][:100]):
                    parsed = token_list(document['text'])
                    covers = [g for g, aliases in enumerate(groups) if found(aliases, parsed)]
                    expected = {'id': str(document['id']), 'title': document['title'], 'rank': rank, 'score': float(document['score']),
                                'covers': covers, 'token_count': len(parsed), 'text_sha256': hashlib.sha256(document['text'].encode()).hexdigest()}
                    assert expected == case['candidates'][rank]
                    pool.append({**expected, 'text': document['text'], 'words': set(parsed)})
                assert case['matrix_sha256'] == hashlib.sha256(json.dumps(case['candidates'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                assert case['pool_covered'] == sorted({g for d in pool for g in d['covers']})
                unique = []
                used_ids = set()
                for d in pool:
                    if d['id'] not in used_ids:
                        used_ids.add(d['id']); unique.append(d)
                by_score = sorted(pool, key=lambda d: -d['score'])
                positive = [d for d in by_score if d['covers']]
                for method in ['rank_first','title_diverse','lexical_mmr','oracle_rank','native_answer_first','deduplicated_answer_first','marginal_coverage_oracle']:
                    for budget in [1,3,6,12]:
                        output = []
                        if method == 'rank_first':
                            output = unique[:budget]
                        elif method == 'title_diverse':
                            seen_titles = set()
                            for d in unique:
                                key = tuple(token_list(d['title']))
                                if key not in seen_titles:
                                    output.append(d);seen_titles.add(key)
                                if len(output) == budget: break
                        elif method == 'oracle_rank':
                            used = set()
                            for d in positive:
                                if d['id'] not in used:
                                    output.append(d);used.add(d['id'])
                                if len(output) == budget: break
                        elif method in ['native_answer_first','deduplicated_answer_first']:
                            used = set()
                            for group in range(len(groups)):
                                options = [d for d in positive if group in d['covers']]
                                if not options: continue
                                d = options[0]
                                if method == 'deduplicated_answer_first' and d['id'] in used: continue
                                output.append(d);used.add(d['id'])
                                if len(output) == budget: break
                            output.sort(key=lambda d: -d['score'])
                        else:
                            options = unique.copy() if method == 'lexical_mmr' else list({d['id']:d for d in reversed(positive)}.values())
                            covered = set()
                            while options and len(output) < budget:
                                if method == 'lexical_mmr':
                                    values = []
                                    for d in options:
                                        overlap = max((len(d['words'] & p['words']) / len(d['words'] | p['words']) if d['words'] | p['words'] else 0 for p in output), default=0)
                                        values.append((.7*(1-d['rank']/100)-.3*overlap, -d['rank'], d))
                                    chosen = max(values,key=lambda v:v[:2])[2]
                                else:
                                    chosen = max(options,key=lambda d:(len(set(d['covers'])-covered),d['score'],-d['rank']))
                                    if not set(chosen['covers'])-covered: break
                                output.append(chosen);covered.update(chosen['covers']);options.remove(chosen)
                        row = rows[split,case['id'],method,budget]
                        ids = [d['id'] for d in output]
                        covered, steps = set(), []
                        for d in output:
                            new = set(d['covers'])-covered;covered.update(d['covers'])
                            steps.append({'id':d['id'],'new_groups':sorted(new),'covered_groups':sorted(covered)})
                        combined = 'Question: '+case['question']
                        if output: combined += '\n\nDocuments: '+'\n'.join(d['title']+' '+d['text'] for d in output)
                        expected = {'selected':ids,'covered':sorted(covered),'recall':len(covered)/len(groups),'full_coverage':len(covered)==len(groups),
                                    'slots':len(ids),'distinct_ids':len(set(ids)),'repeated_slots':len(ids)-len(set(ids)),
                                    'output_tokens':len(token_list(combined)),'steps':steps}
                        assert all(row[k] == v for k,v in expected.items()), (split,case['id'],method,budget)
                native_inputs.append({'id':case['id'],'question':case['question'],'groups':groups,
                                      'docs':pool,'native_selected':rows[split,case['id'],'native_answer_first',3]['selected']})
                count += 1
                if count % 100 == 0: print('checked',split,count,flush=True)
        assert count == manifest['splits'][split]
        adaptations[split] = {'queries':count,'empty_groups_removed':removed,'alias_mapping_routes':routes}
    assert len(result['summaries']) == 56
    assert len({(s['split'],s['method'],s['budget']) for s in result['summaries']}) == 56
    for summary in result['summaries']:
        selected = [r for r in result['rows'] if (r['split'],r['method'],r['budget']) == (summary['split'],summary['method'],summary['budget'])]
        assert len(selected) == summary['queries'] == manifest['splits'][summary['split']]
        for key in ['recall','full_coverage','slots','distinct_ids','repeated_slots','output_tokens']:
            assert summary[key] == sum(r[key] for r in selected)/len(selected)
        assert summary['covered_groups'] == sum(len(r['covered']) for r in selected)
    ids = [c['id'] for c in result['cases'] if c['split']=='test']
    delta = [rows['test',q,'deduplicated_answer_first',3]['recall']-rows['test',q,'native_answer_first',3]['recall'] for q in ids]
    strong = [rows['test',q,'deduplicated_answer_first',3]['recall']-rows['test',q,'marginal_coverage_oracle',3]['recall'] for q in ids]
    full = sum(rows['test',q,'deduplicated_answer_first',3]['full_coverage']-rows['test',q,'native_answer_first',3]['full_coverage'] for q in ids)/len(ids)
    assert result['primary'] == {'split':'test','budget':3,'recall_difference':intervals(delta),'full_coverage_difference':full,
                                 'target_met':sum(delta)/len(delta)>=.02 and full>=0,'deduplicated_minus_strong_oracle':intervals(strong)}
    from native_check import verify
    native = verify(native_inputs)
    report = {'passed':True,'study_sha256':hashlib.sha256(raw).hexdigest(),'queries':1973,'comparison_rows':55244,
              'adaptations':adaptations,'primary':result['primary'],'native_validation_passed':native['passed'],
              'imports_producer':False,'scope':'Independently reconstructs input adaptation, Unicode token matches, seven selectors, metrics and fixed bootstrap from raw released pools. Actual native selected functions checked separately. Not a downstream retrieval/LLM evaluation.'}
    (path.parent/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2),flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('path',nargs='?',type=Path,default=ROOT/'results/study.json.gz')
    check(parser.parse_args().path)
