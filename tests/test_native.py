import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from native_check import SOURCE, isolated_namespace


@unittest.skipUnless(SOURCE.exists(), 'Pinned private native source is not fetched')
class NativeSelectorContracts(unittest.TestCase):
    def test_actual_native_optional_path_repeats_a_multi_answer_document(self):
        ns = isolated_namespace()
        docs = [{'id':'shared','title':'Shared','text':'Alpha Beta','score':2},
                {'id':'other','title':'Other','text':'Gamma','score':1}]
        groups = {'answer_list':[{'aliases':[name],'answer_text':name} for name in ['Alpha','Beta','Gamma']]}
        original = ns['concatenate_top_n_golds']
        captured = []
        def collect(query, selected, top_n=3):
            captured.append([d['id'] for d in sorted(selected,key=lambda d:-d['score'])[:top_n]])
            return original(query,selected,top_n)
        ns['concatenate_top_n_golds'] = collect
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            (base/'source.jsonl').write_text(json.dumps(groups)+'\n')
            (base/'pools.jsonl').write_text(json.dumps({'id':'fixture','question':'q','ctxs':docs})+'\n')
            with contextlib.redirect_stdout(io.StringIO()):
                for budget in [1,3,6,12]:
                    ns['step3_concatenate_top_n_unique_input'](str(base/'pools.jsonl'),str(base/'out.json'),str(base/'source.jsonl'),top_n=budget)
        self.assertEqual(captured,[['shared'],['shared','shared','other'],['shared','shared','other'],['shared','shared','other']])


if __name__ == '__main__':
    unittest.main()
