import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('export_context',ROOT/'scripts/export_context.py')
export=importlib.util.module_from_spec(spec);spec.loader.exec_module(export)


@unittest.skipUnless((ROOT/'results/validation.json').exists(),'Validated first study required for export integration')
class ContextExportContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=(ROOT/'results/study.json.gz').read_bytes();study=json.loads(gzip.decompress(raw))
        row=next(r for r in study['rows'] if r['split']=='dev' and r['method']=='native_answer_first' and r['budget']==3)
        asset=next(a for a in json.loads((ROOT/'data/input-manifest.json').read_text())['files'] if a['split']=='dev')
        cls.manifest={'schema':'answer-budget-context-v1','study_sha256':hashlib.sha256(raw).hexdigest(),'input_sha256':asset['sha256'],
                      'split':'dev','id':row['id'],'budget':3,'method':row['method'],'selected_ids':row['selected'],'oracle_annotation_access':True}

    def test_actual_export_preserves_ids_and_formats_a_local_retriever_input(self):
        payload,receipt=export.build_context(self.manifest)
        self.assertEqual(receipt['selected_ids'],self.manifest['selected_ids'])
        self.assertEqual(payload[0]['input'],payload[0]['question'])
        self.assertTrue(payload[0]['question'].startswith('Question: '))
        self.assertEqual(payload[0]['answers'],[])
        self.assertFalse(receipt['manual_preview_excluded_from_study'])

    def test_forged_study_identity_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'Study identity'):
            export.build_context({**self.manifest,'study_sha256':'0'*64})

    def test_gold_access_cannot_be_hidden(self):
        with self.assertRaisesRegex(ValueError,'Gold-label access'):
            export.build_context({**self.manifest,'oracle_annotation_access':False})

    def test_extra_or_out_of_pool_manual_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError,'outside'):
            export.build_context({**self.manifest,'method':'manual','selected_ids':['not-a-real-passage']})
        with self.assertRaisesRegex(ValueError,'occupied-slot'):
            export.build_context({**self.manifest,'selected_ids':['x']*4})


if __name__=='__main__':unittest.main()
