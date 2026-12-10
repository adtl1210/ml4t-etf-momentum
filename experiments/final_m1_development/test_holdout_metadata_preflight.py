import json
import tempfile
import unittest
from pathlib import Path
import yaml
from holdout_metadata_preflight import inspect,sha


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.setup=self.root/'setup.yaml';self.lock=self.root/'lock.json';self.source=self.root/'source.py';self.candidate=self.root/'candidate';self.candidate.mkdir()
        self.setup.write_text(yaml.safe_dump({'selection':{'final_primary_strategy':'LightGBM'},'holdout':{'state':'SEALED_NOT_APPROVED'}}))
        self.lock.write_text(json.dumps({'setup_sha256':sha(self.setup)}));self.source.write_text('# fake candidate source')
        plan={'setup_sha256':sha(self.setup),'lock_sha256':sha(self.lock),'script_sha256':sha(self.source),'holdout_used':False}
        (self.candidate/'plan.json').write_text(json.dumps(plan))
        for name in ('candidate_signal_20231229.csv','lightgbm_candidate.txt'): (self.candidate/name).write_text('fabricated test artifact')
        outputs={n:sha(self.candidate/n) for n in ('plan.json','candidate_signal_20231229.csv','lightgbm_candidate.txt')}
        receipt={'holdout_used':False,'decision_date':'2023-12-29','training_last_label_end':'2023-12-01','risk_return_months':24,'outputs':outputs}
        (self.candidate/'receipt.json').write_text(json.dumps(receipt))
    def tearDown(self):self.tmp.cleanup()
    def run_check(self):return inspect(self.setup,self.lock,self.source,self.candidate)
    def test_passing_metadata_does_not_open_holdout(self):
        r=self.run_check();self.assertEqual(r['candidate_checks'],'PASS');self.assertEqual(r['holdout_status'],'SEALED_NOT_READY');self.assertFalse(r['open_authorized'])
    def test_changed_candidate_or_source_rejected(self):
        (self.candidate/'lightgbm_candidate.txt').write_text('tampered')
        with self.assertRaisesRegex(ValueError,'artifact hash'):self.run_check()
    def test_changed_setup_rejected(self):
        self.setup.write_text(self.setup.read_text()+'# changed\n')
        with self.assertRaisesRegex(ValueError,'changed'):self.run_check()
