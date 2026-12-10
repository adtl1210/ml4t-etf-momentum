import tempfile
import unittest
from pathlib import Path
from verify_selected_m1_snapshot import sha, verify_inputs


class SnapshotIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        (self.root/'raw_development').mkdir();self.builder=self.root/'builder.py';self.source=self.root/'source.csv'
        self.builder.write_text('synthetic builder');self.source.write_text('synthetic evidence')
        self.symbols=[f'T{i:02}' for i in range(20)]
        raw={}
        for s in self.symbols:
            p=self.root/'raw_development'/f'{s}_2006_2023.csv';p.write_text('invented');raw[p.name]=sha(p)
        derived={};metadata={}
        for n in ['panel_corrected.parquet','features_monthly_corrected.parquet']:
            p=self.root/n;p.write_text('invented');derived[n]=sha(p)
        for n in ['access_audit.json','correction_receipt.json']:
            p=self.root/n;p.write_text('{}');metadata[n]=sha(p)
        self.manifest={'classification':'USER_SELECTED_M1_DEVELOPMENT_SNAPSHOT_NOT_FROZEN','holdout_used':False,
                       'universe':self.symbols,'builder_sha256':sha(self.builder),'qqq_source_sha256':sha(self.source),
                       'vendor_csv_sha256':raw,'data_file_sha256':derived,'metadata_sha256':metadata}
    def tearDown(self): self.tmp.cleanup()
    def test_valid_files_then_tampering(self):
        self.assertEqual(len(verify_inputs(self.root,self.manifest,self.builder,self.source)),24)
        (self.root/'raw_development'/'T00_2006_2023.csv').write_text('altered')
        with self.assertRaisesRegex(ValueError,'hash mismatch'):
            verify_inputs(self.root,self.manifest,self.builder,self.source)
    def test_missing_derived_or_holdout_classification_rejected(self):
        del self.manifest['data_file_sha256']['panel_corrected.parquet']
        with self.assertRaisesRegex(ValueError,'derived'):
            verify_inputs(self.root,self.manifest,self.builder,self.source)
        self.manifest['holdout_used']=True
        with self.assertRaisesRegex(ValueError,'classification'):
            verify_inputs(self.root,self.manifest,self.builder,self.source)
