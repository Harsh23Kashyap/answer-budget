import ast
import contextlib
import functools
import hashlib
import io
import json
import os
import typing
import unicodedata
from pathlib import Path
import regex

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'sources/RVR/inference/multi_round.py'
NAMES = {'_normalize', 'SimpleTokenizer', 'has_answer', 'get_answer_groups',
         'concatenate_top_n_golds', 'step3_concatenate_top_n_unique_input'}


def isolated_namespace():
    raw = SOURCE.read_bytes()
    expected = json.loads((ROOT / 'data/native-source.json').read_text())['sha256']
    assert hashlib.sha256(raw).hexdigest() == expected
    tree = ast.parse(raw)
    nodes = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in NAMES]
    assert {node.name for node in nodes} == NAMES
    namespace = {'json': json, 'os': os, 'regex': regex, 'unicodedata': unicodedata,
                 **{k: getattr(typing, k) for k in ['List', 'Dict', 'Any', 'Set']}}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SOURCE), 'exec'), namespace)
    tokenizer = namespace['SimpleTokenizer']
    tokenizer.tokenize = functools.lru_cache(maxsize=4096)(tokenizer.tokenize)
    return namespace


def verify(cases):
    ns = isolated_namespace()
    checker = ns['has_answer']
    tokenizer = ns['SimpleTokenizer']()
    selected = []
    original_concat = ns['concatenate_top_n_golds']

    def capture(query, documents, top_n=3):
        selected.append([d['id'] for d in sorted(documents, key=lambda d: -float(d.get('score', 0)))[:top_n]])
        return original_concat(query, documents, top_n)

    ns['concatenate_top_n_golds'] = capture
    source_rows, positive_rows, expected_ids = [], [], []
    match_checks = 0
    for case in cases:
        for doc in case['docs']:
            for group, aliases in enumerate(case['groups']):
                assert checker(aliases, doc['text'], tokenizer) == (group in doc['covers'])
                match_checks += 1
        source_rows.append({'answer_list': [{'aliases': g, 'answer_text': g[0]} for g in case['groups']]})
        positive_rows.append({'id': case['id'], 'question': case['question'],
                              'ctxs': [{k: d[k] for k in ['id', 'title', 'text', 'score']} for d in case['docs'] if d['covers']]})
        expected_ids.append(case['native_selected'])
    base = ROOT / 'analysis/native-check'
    base.mkdir(exist_ok=True)
    source = base / 'source.jsonl'
    inputs = base / 'positive-pools.jsonl'
    for path, rows in [(source, source_rows), (inputs, positive_rows)]:
        with path.open('w') as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + '\n')
    with (base / 'stdout.txt').open('w') as stream, contextlib.redirect_stdout(stream):
        ns['step3_concatenate_top_n_unique_input'](str(inputs), str(base / 'native-output.json'), str(source), top_n=3)
    assert selected == expected_ids
    report = {'passed': True, 'natural_queries': len(cases), 'budget': 3, 'candidate_group_match_checks': match_checks,
              'selected_ids_sha256': hashlib.sha256(json.dumps(selected, separators=(',', ':')).encode()).hexdigest(),
              'native_source': json.loads((ROOT / 'data/native-source.json').read_text()),
              'scope': 'Actual pinned native selected functions in an isolated namespace; tokenizer pure-method memoization only. Every actual group/passage match checked. M=3 selection checked on all natural queries. No provider/model imports or full GPU pipeline.'}
    path = ROOT / 'results/native-validation.json'
    if path.exists():
        assert json.loads(path.read_text()) == report, 'First native proof must not be overwritten'
    else:
        path.write_text(json.dumps(report, indent=2) + '\n')
    return report
