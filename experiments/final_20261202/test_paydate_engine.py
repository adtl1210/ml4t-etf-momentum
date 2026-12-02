import unittest
from datetime import date
import pandas as pd
from paydate_engine.etfmom.backtest import MonthlyCashEngine

class PaydateEngineTests(unittest.TestCase):
 def daily(self):
  dates=pd.bdate_range('2018-01-02','2018-01-10')
  return pd.DataFrame({'date':dates,'ticker':'FAKE','open':100.,'close':100.,'adv20_shares':1000000.,
    'distribution':[1. if d==pd.Timestamp('2018-01-04') else 0. for d in dates]})
 def run_path(self,verify):
  dates={('FAKE',date(2018,1,4)):date(2018,1,8)} if verify else {}
  e=MonthlyCashEngine(self.daily(),pd.Timestamp('2018-01-03'),pd.Timestamp('2018-01-10'),dates)
  return e.run({pd.Timestamp('2018-01-03'):{'FAKE':.5}},per_leg_bps=5.,kill_switch=False,
               seed_previous_close=True,expected_prior_session='2018-01-02',liquidate_at_end=False)
 def test_verified_release_and_unknown_remains_restricted(self):
  verified=self.run_path(True);unknown=self.run_path(False)
  a=verified['nav'].set_index('date');b=unknown['nav'].set_index('date')
  claim=a.loc['2018-01-04','distribution_receivables']
  self.assertGreater(claim,0)
  self.assertEqual(a.loc['2018-01-05','distribution_receivables'],claim)
  self.assertEqual(a.loc['2018-01-08','distribution_receivables'],0)
  self.assertAlmostEqual(a.loc['2018-01-08','cash']-a.loc['2018-01-05','cash'],claim)
  self.assertEqual(b.loc['2018-01-10','distribution_receivables'],claim)
  self.assertAlmostEqual(a.loc['2018-01-08','nav'],b.loc['2018-01-08','nav'])
  self.assertEqual(int(verified['events'].kind.eq('verified_dividend_paid').sum()),1)

if __name__=='__main__':unittest.main()
