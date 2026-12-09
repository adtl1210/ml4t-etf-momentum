import tempfile
import unittest
from pathlib import Path
import yaml
from locked_development_run import CODE, INPUTS, digest, validate


class LockTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.setup = self.root/'setup.yaml'
        self.setup.write_text(yaml.safe_dump({'selection':{'final_primary_strategy':'LightGBM'},
                                             'holdout':{'state':'SEALED_NOT_APPROVED'}}))
        self.inputs = {}
        for role in INPUTS:
            p = self.root/role
            p.write_text('input '+role)
            self.inputs[role] = p
        for name in CODE:
            p = self.root/name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('code '+name)
        self.lock = {'setup_sha256':digest(self.setup),
                     'inputs':{k:digest(v) for k,v in self.inputs.items()},
                     'code':{k:digest(self.root/k) for k in CODE}}

    def tearDown(self): self.temp.cleanup()

    def test_accepted_only_if_all_match(self):
        self.assertEqual(validate(self.setup,self.lock,self.inputs,self.root)['selection']['final_primary_strategy'],'LightGBM')
        self.inputs['panel'].write_text('changed')
        with self.assertRaisesRegex(ValueError,'input hash'): validate(self.setup,self.lock,self.inputs,self.root)

    def test_modified_setup_and_unsealed_holdout_are_rejected(self):
        self.setup.write_text(self.setup.read_text()+'# changed\n')
        with self.assertRaisesRegex(ValueError,'setup'): validate(self.setup,self.lock,self.inputs,self.root)
        self.setup.write_text(yaml.safe_dump({'selection':{'final_primary_strategy':'LightGBM'},'holdout':{'state':'OPEN'}}))
        with self.assertRaisesRegex(ValueError,'sealed'): validate(self.setup,self.lock,self.inputs,self.root)

    def test_missing_or_modified_code_is_rejected(self):
        del self.lock['code'][CODE[0]]
        with self.assertRaisesRegex(ValueError,'code roles'): validate(self.setup,self.lock,self.inputs,self.root)
