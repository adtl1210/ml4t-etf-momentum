import unittest
import pandas as pd
from adaptive_account import simulate as synthetic_simulate
from development_account import simulate as development_simulate
from test_adaptive_account import fixture

class DevelopmentAccountGuardTests(unittest.TestCase):
 def test_same_synthetic_account_with_explicit_development_scope(self):
  _,bars,market,decisions=fixture(crash=True)
  a=synthetic_simulate(bars,decisions,market,synthetic=True)
  b=development_simulate(bars,decisions,market,development=True)
  for name in ('nav','trades'):pd.testing.assert_frame_equal(a[name],b[name])
  self.assertEqual(a['events'],b['events'])
 def test_rejects_2024_and_missing_scope(self):
  _,bars,market,decisions=fixture()
  with self.assertRaises(ValueError):development_simulate(bars,decisions,market)
  bars.loc[bars.index[0],'date']=pd.Timestamp('2024-01-01')
  with self.assertRaises(ValueError):development_simulate(bars,decisions,market,development=True)
