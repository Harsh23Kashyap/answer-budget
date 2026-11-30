import argparse
import datetime
import gzip
import hashlib
import json
import random
import time
from pathlib import Path
from inputs import raw_cases, check_input_files
from matching import coverage, tokens
from packing import METHODS, BUDGETS, select, measure

ROOT = Path(__file__).resolve().parent


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def bootstrap(values):
    rng = random.Random(20261130)
    count = len(values)
    samples = sorted(sum(values[rng.randrange(count)] for _ in range(count)) / count for _ in range(10000))
    return {'mean': sum(values) / count, 'low': samples[249], 'high': samples[9749],
            'trials': 10000, 'seed': 20261130, 'unit': 'query', 'percentile_indices': [249, 9749]}


def run(out):
    check_input_files()
    frozen = json.loads((ROOT / 'results/freeze.json').read_text())
    for path, sha in frozen['files'].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == sha, path
    out.mkdir(parents=True, exist_ok=True)
    destination = out / 'study.json.gz'
    assert not destination.exists() and not (out / 'progress.jsonl').exists(), 'First outputs must not be overwritten'
    started = time.monotonic()
    cases, rows = [], []
    try:
        for split in ('dev', 'test'):
            seen = set()
            for index, case in enumerate(raw_cases(split)):
                assert case['id'] not in seen
                seen.add(case['id'])
                for doc in case['docs']:
                    parsed = tokens(doc['text'])
                    doc['term_set'] = set(parsed)
                    doc['covers'] = coverage(case['groups'], parsed)
                    doc['token_count'] = len(parsed)
                public = {k: case[k] for k in ('id', 'question', 'groups', 'raw_line_sha256', 'publisher_context_count', 'group_adapter')}
                public['split'] = split
                public['candidates'] = [{k: d[k] for k in ('id', 'title', 'rank', 'score', 'covers', 'token_count')} |
                                        {'text_sha256': hashlib.sha256(d['text'].encode()).hexdigest()} for d in case['docs']]
                public['pool_covered'] = sorted({g for d in case['docs'] for g in d['covers']})
                public['matrix_sha256'] = digest(public['candidates'])
                cases.append(public)
                for method in METHODS:
                    for budget in BUDGETS:
                        selected = select(case['docs'], len(case['groups']), method, budget)
                        rows.append({'id': case['id'], 'split': split, 'method': method, 'budget': budget,
                                     **measure(selected, len(case['groups']), case['question'])})
                with (out / 'progress.jsonl').open('a') as stream:
                    stream.write(json.dumps({'split': split, 'index': index, 'id': case['id'], 'rows_retained': len(rows)}) + '\n')
                if (index + 1) % 100 == 0:
                    print(split, index + 1, len(rows), flush=True)
            assert len(seen) == {'dev': 990, 'test': 983}[split]
        summaries = []
        for split in ('dev', 'test'):
            for method in METHODS:
                for budget in BUDGETS:
                    subset = [r for r in rows if r['split'] == split and r['method'] == method and r['budget'] == budget]
                    assert len(subset) == {'dev': 990, 'test': 983}[split]
                    summaries.append({'split': split, 'method': method, 'budget': budget, 'queries': len(subset),
                                      **{key: sum(r[key] for r in subset) / len(subset) for key in
                                         ('recall', 'full_coverage', 'slots', 'distinct_ids', 'repeated_slots', 'output_tokens')},
                                      'covered_groups': sum(len(r['covered']) for r in subset)})
        lookup = {(r['id'], r['method']): r for r in rows if r['split'] == 'test' and r['budget'] == 3}
        ids = [c['id'] for c in cases if c['split'] == 'test']
        delta = [lookup[q, 'deduplicated_answer_first']['recall'] - lookup[q, 'native_answer_first']['recall'] for q in ids]
        full_delta = sum(lookup[q, 'deduplicated_answer_first']['full_coverage'] - lookup[q, 'native_answer_first']['full_coverage'] for q in ids) / len(ids)
        strong = [lookup[q, 'deduplicated_answer_first']['recall'] - lookup[q, 'marginal_coverage_oracle']['recall'] for q in ids]
        result = {'schema': 'answer-budget-study-v1', 'recorded': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  'input_manifest_sha256': hashlib.sha256((ROOT / 'data/input-manifest.json').read_bytes()).hexdigest(),
                  'cases': cases, 'rows': rows, 'summaries': summaries,
                  'primary': {'split': 'test', 'budget': 3, 'recall_difference': bootstrap(delta),
                              'full_coverage_difference': full_delta, 'target_met': sum(delta) / len(delta) >= .02 and full_delta >= 0,
                              'deduplicated_minus_strong_oracle': bootstrap(strong)},
                  'seconds': time.monotonic() - started,
                  'scope': 'Context selection on original released BM25 pools; oracle gold access disclosed. No downstream retrieval/model-generation/training experiment.'}
        encoded = json.dumps(result, sort_keys=True, separators=(',', ':')).encode()
        destination.write_bytes(gzip.compress(encoded, mtime=0))
        print(json.dumps({'queries': len(cases), 'comparisons': len(rows), 'primary': result['primary'],
                          'sha256': hashlib.sha256(destination.read_bytes()).hexdigest(), 'seconds': result['seconds']}, indent=2), flush=True)
    except Exception as error:
        (out / 'failure.json').write_text(json.dumps({'error': repr(error), 'cases_completed': len(cases), 'rows_completed': len(rows)}, indent=2) + '\n')
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=ROOT / 'results')
    run(parser.parse_args().out)
