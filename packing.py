from matching import tokens

METHODS = ('rank_first', 'title_diverse', 'lexical_mmr', 'oracle_rank',
           'native_answer_first', 'deduplicated_answer_first', 'marginal_coverage_oracle')
BUDGETS = (1, 3, 6, 12)


def distinct(documents):
    seen = set()
    result = []
    for doc in documents:
        if doc['id'] not in seen:
            seen.add(doc['id'])
            result.append(doc)
    return result


def select(documents, group_count, method, budget):
    ranked = distinct(documents)
    scored = sorted(documents, key=lambda d: -d['score'])
    chosen = []
    if method == 'rank_first':
        return ranked[:budget]
    if method == 'title_diverse':
        titles = set()
        for doc in ranked:
            title = ' '.join(tokens(doc['title']))
            if title not in titles:
                titles.add(title)
                chosen.append(doc)
            if len(chosen) == budget:
                break
        return chosen
    if method == 'lexical_mmr':
        remaining = ranked.copy()
        while remaining and len(chosen) < budget:
            def utility(doc):
                maximum = max((len(doc['term_set'] & p['term_set']) / len(doc['term_set'] | p['term_set'])
                               if doc['term_set'] | p['term_set'] else 0 for p in chosen), default=0)
                return .7 * (1 - doc['rank'] / 100) - .3 * maximum
            best = max(remaining, key=lambda d: (utility(d), -d['rank']))
            chosen.append(best)
            remaining.remove(best)
        return chosen
    positive = [d for d in scored if d['covers']]
    if method == 'oracle_rank':
        return distinct(positive)[:budget]
    if method in ('native_answer_first', 'deduplicated_answer_first'):
        seen = set()
        for group in range(group_count):
            doc = next((d for d in positive if group in d['covers']), None)
            if doc is None or method == 'deduplicated_answer_first' and doc['id'] in seen:
                continue
            chosen.append(doc)
            seen.add(doc['id'])
            if len(chosen) == budget:
                break
        return sorted(chosen, key=lambda d: -d['score'])
    if method == 'marginal_coverage_oracle':
        remaining = distinct(positive)
        seen = set()
        while remaining and len(chosen) < budget:
            best = max(remaining, key=lambda d: (len(set(d['covers']) - seen), d['score'], -d['rank']))
            if not set(best['covers']) - seen:
                break
            chosen.append(best)
            seen.update(best['covers'])
            remaining.remove(best)
        return chosen
    raise ValueError(f'Unknown packing method: {method}')


def measure(selected, group_count, query):
    seen = set()
    steps = []
    for doc in selected:
        new = set(doc['covers']) - seen
        seen.update(doc['covers'])
        steps.append({'id': doc['id'], 'new_groups': sorted(new), 'covered_groups': sorted(seen)})
    combined = f'Question: {query}'
    if selected:
        combined += '\n\nDocuments: ' + '\n'.join(f"{d['title']} {d['text']}" for d in selected)
    ids = [d['id'] for d in selected]
    return {'selected': ids, 'covered': sorted(seen), 'recall': len(seen) / group_count,
            'full_coverage': len(seen) == group_count, 'slots': len(ids),
            'distinct_ids': len(set(ids)), 'repeated_slots': len(ids) - len(set(ids)),
            'output_tokens': len(tokens(combined)), 'steps': steps}
