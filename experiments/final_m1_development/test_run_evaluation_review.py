import tempfile
import unittest
from pathlib import Path
from run_evaluation_review import main

class RunnerGateTests(unittest.TestCase):
 def test_missing_authorization_fails_before_read_or_write(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);args=[]
   for name in ('freeze-record','dev-raw-dir','dev-panel','selection-manifest','download-receipt','holdout-dir','access-record','output-dir'):
    args.extend(['--'+name,str(root/name)])
   args.extend(['--confirm','wrong'])
   with self.assertRaisesRegex(ValueError,'authorization'):main(args)
   self.assertFalse((root/'access-record').exists())
   self.assertFalse((root/'output-dir').exists())

if __name__=='__main__':unittest.main()
