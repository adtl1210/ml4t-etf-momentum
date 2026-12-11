import unittest
from pit_asof_contract import select_asof

class PitAsOfTests(unittest.TestCase):
 def setUp(self):self.base={'entity':'ETF','field':'distribution','period_end':'2023-12-31','available_at':'2024-01-04T20:00:00Z','value':1.0,'source':'filing accession'}
 def test_later_publication_is_not_backdated(self):self.assertEqual(select_asof([self.base],'2024-01-04T19:59:59Z'),[])
 def test_timestamp_offset_and_inclusive_boundary(self):self.assertEqual(len(select_asof([self.base],'2024-01-04T15:00:00-05:00')),1)
 def test_revisions_only_when_available(self):
  revision={**self.base,'available_at':'2024-02-01T14:00:00Z','value':2.0}
  self.assertEqual(select_asof([revision,self.base],'2024-01-31T20:00:00Z')[0]['value'],1.0)
  self.assertEqual(select_asof([self.base,revision],'2024-02-01T14:00:00Z')[0]['value'],2.0)
 def test_missing_naive_or_conflicting_record_fails(self):
  with self.assertRaises(ValueError):select_asof([{**self.base,'available_at':None}],'2024-01-04T20:00:00Z')
  with self.assertRaises(ValueError):select_asof([self.base],'2024-01-04T20:00:00')
  with self.assertRaises(ValueError):select_asof([self.base,{**self.base,'value':99}],'2024-01-04T20:00:00Z')
if __name__=='__main__':unittest.main()
