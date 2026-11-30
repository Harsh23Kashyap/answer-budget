import gzip
import hashlib
import json
import math
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def raw_cases(split):
    with gzip.open(ROOT / f'sources/qampari_bm25_{split}.jsonl.gz', 'rb') as stream:
        for line in stream:
            row = json.loads(line)
            answers = row['answers']
            mapping = row['ans_mappings']
            groups = []
            adapter = []
            def key(value):
                return ''.join(c for c in unicodedata.normalize('NFD', value).casefold() if c.isalnum())
            for answer in answers:
                exact = answer in mapping
                alternatives = [candidate for candidate in mapping if key(candidate) == key(answer)]
                matched = answer if exact else alternatives[0] if len(alternatives) == 1 else None
                aliases = mapping[matched] if matched is not None else []
                adapter.append({'canonical': answer, 'mapping_key': matched, 'route': 'exact' if exact else 'unique_normalized' if matched is not None else 'canonical_only'})
                if isinstance(aliases, str):
                    aliases = [aliases]
                assert isinstance(aliases, list) and all(isinstance(a, str) for a in aliases)
                group = list(dict.fromkeys([*[a for a in aliases if a.strip()], *([matched] if matched is not None else []), answer]))
                group = [a for a in group if a.strip()]
                adapter[-1]['retained'] = bool(group)
                adapter[-1]['group_index'] = len(groups) if group else None
                if group:
                    groups.append(group)
            assert isinstance(row['id'], (str, int)) and row['question'].strip() and groups
            assert len(row['ctxs']) >= 100
            docs, seen = [], {}
            for rank, source in enumerate(row['ctxs'][:100]):
                identifier, title, text = str(source['id']), source['title'], source['text']
                score = float(source['score'])
                assert identifier and isinstance(title, str) and isinstance(text, str) and math.isfinite(score)
                if identifier in seen:
                    assert seen[identifier] == (title, text), f'Conflicting passage {identifier}'
                seen[identifier] = title, text
                docs.append({'id': identifier, 'title': title, 'text': text, 'rank': rank, 'score': score})
            yield {'id': str(row['id']), 'question': row['question'], 'groups': groups, 'docs': docs,
                   'raw_line_sha256': hashlib.sha256(line).hexdigest(), 'publisher_context_count': len(row['ctxs']), 'group_adapter': adapter}


def check_input_files():
    manifest = json.loads((ROOT / 'data/input-manifest.json').read_text())
    for item in manifest['files']:
        path = ROOT / f"sources/qampari_bm25_{item['split']}.jsonl.gz"
        assert path.stat().st_size == item['bytes']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
    return manifest


if __name__ == '__main__':
    inventory = []
    for split in ('dev', 'test'):
        seen = set()
        counts = []
        routes = {}
        empty_groups = 0
        for case in raw_cases(split):
            assert case['id'] not in seen
            seen.add(case['id'])
            counts.append(case['publisher_context_count'])
            for item in case['group_adapter']:
                routes[item['route']] = routes.get(item['route'], 0) + 1
                empty_groups += not item['retained']
        assert len(seen) == {'dev': 990, 'test': 983}[split]
        inventory.append({'split': split, 'queries': len(seen), 'minimum_contexts': min(counts),
                          'maximum_contexts': max(counts), 'alias_mapping_routes': routes, 'empty_groups_removed': empty_groups, 'outcomes_scored': False})
    print(json.dumps(inventory, indent=2))
