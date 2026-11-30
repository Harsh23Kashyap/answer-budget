import unittest
from matching import coverage, tokens
from packing import select, measure


def doc(name, rank, covers, text='shared text', title=None, score=None):
    return {'id': name, 'rank': rank, 'covers': covers, 'text': text, 'title': title or name,
            'score': 100 - rank if score is None else score, 'term_set': set(tokens(text))}


class PackingContracts(unittest.TestCase):
    def test_aliases_keep_group_identity_and_token_boundaries(self):
        self.assertEqual(coverage([['Café', 'Coffee house'], ['art']], tokens('A CAFÉ, not a cart.')), [0])

    def test_native_repeated_slots_and_deduplicated_continuation(self):
        docs = [doc('shared', 0, [0, 1]), doc('other', 1, [2])]
        native = select(docs, 3, 'native_answer_first', 2)
        corrected = select(docs, 3, 'deduplicated_answer_first', 2)
        self.assertEqual([d['id'] for d in native], ['shared', 'shared'])
        self.assertEqual([d['id'] for d in corrected], ['shared', 'other'])
        self.assertEqual(measure(native, 3, 'q')['repeated_slots'], 1)

    def test_full_coverage_is_not_thresholded_by_slot_budget(self):
        result = measure([doc('many', 0, [0, 1])], 3, 'q')
        self.assertFalse(result['full_coverage'])
        self.assertAlmostEqual(result['recall'], 2 / 3)

    def test_greedy_control_prefers_new_groups_and_has_stable_ties(self):
        docs = [doc('one', 0, [0]), doc('many', 1, [0, 1]), doc('last', 2, [2])]
        self.assertEqual([d['id'] for d in select(docs, 3, 'marginal_coverage_oracle', 2)], ['many', 'last'])

    def test_no_positive_passages_does_not_invent_context(self):
        docs = [doc('empty', 0, [])]
        for method in ['oracle_rank', 'native_answer_first', 'deduplicated_answer_first', 'marginal_coverage_oracle']:
            self.assertEqual(select(docs, 3, method, 6), [])

    def test_nonoracle_methods_ignore_gold_labels(self):
        docs = [doc('a', 0, [0], text='apple red'), doc('b', 1, [], text='apple red'), doc('c', 2, [1], text='ocean blue')]
        changed = [{**d, 'covers': [8, 9]} for d in docs]
        for method in ['rank_first', 'title_diverse', 'lexical_mmr']:
            self.assertEqual([d['id'] for d in select(docs, 2, method, 2)], [d['id'] for d in select(changed, 2, method, 2)])

    def test_tied_native_scores_keep_original_rank_and_group_exhaustion(self):
        docs = [doc('first', 0, [0], score=1), doc('second', 1, [0], score=1)]
        self.assertEqual([d['id'] for d in select(docs, 1, 'native_answer_first', 12)], ['first'])

    def test_empty_alias_is_not_a_universal_match(self):
        self.assertEqual(coverage([['', 'Alpha']], tokens('Beta')), [])


if __name__ == '__main__':
    unittest.main()
