import tempfile,unittest
from pathlib import Path
from compare_rule20_runs import EXPECTED,compare

class CompareRuleTests(unittest.TestCase):
 def create(self,folder):
  for name in EXPECTED:(folder/name).write_text('date,nav\n2020-01-02,100.00\n')
 def test_matching_and_value_change(self):
  with tempfile.TemporaryDirectory() as t:
   a,b=Path(t)/'a',Path(t)/'b';a.mkdir();b.mkdir();self.create(a);self.create(b)
   self.assertEqual(compare(a,b)['byte_matches'],13)
   (b/'decisions.csv').write_text('date,nav\n2020-01-02,200.00\n')
   result=compare(a,b);self.assertEqual((result['byte_matches'],result['value_matches']),(12,12))
 def test_guard_holdout_date(self):
  with tempfile.TemporaryDirectory() as t:
   a,b=Path(t)/'a',Path(t)/'b';a.mkdir();b.mkdir();self.create(a);self.create(b)
   (b/'decisions.csv').write_text('date,nav\n2024-01-02,100.00\n')
   with self.assertRaises(ValueError):compare(a,b)

if __name__=='__main__':unittest.main()
