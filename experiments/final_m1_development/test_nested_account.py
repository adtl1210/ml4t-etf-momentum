import unittest
import pandas as pd
from test_adaptive_account import fixture
from development_account import simulate as baseline
from nested_account import simulate as nested

class NestedAccountTests(unittest.TestCase):
 def test_constant_schedule_matches_prior_account(self):
  _,bars,market,decisions=fixture(crash=True)
  a=baseline(bars,decisions,market,development=True)
  b=nested(bars,decisions,market,candidate={2020:'A'},development=True)
  for k in ['nav','trades']:pd.testing.assert_frame_equal(a[k],b[k])
  self.assertEqual([{k:v for k,v in e.items() if k!='candidate'} for e in b['events']],a['events'])
 def test_missing_year_candidate_fails_closed(self):
  _,bars,market,decisions=fixture()
  with self.assertRaises(ValueError):nested(bars,decisions,market,candidate={},development=True)

 def test_annual_candidate_switch_keeps_account_state(self):
  days=pd.bdate_range('2019-01-31','2020-02-28');names=['SPY','A','B','C','D'];rows=[]
  for d in days:
   for s in names:
    rows.append({'date':d,'ticker':s,'open':100.,'close':100.,'distribution':.01,'adv20_shares':1e6})
  bars=pd.DataFrame(rows);market={d:{'vol':.1,'q80':.2,'above_ma200':True,'mom63_positive':True} for d in days}
  ends=pd.Series(days,index=days).groupby(days.to_period('M')).max();decisions={d:{s:.2 for s in names} for d in ends}
  out=nested(bars,decisions,market,candidate={2019:'A',2020:'B'},development=True)
  e=next(x for x in out['events'] if x['date']==pd.Timestamp('2020-01-01'))
  n=out['nav'].set_index('date').loc[pd.Timestamp('2020-01-01')]
  self.assertEqual(e['candidate'],'B')
  self.assertGreater(n.position_value,0.)
  self.assertGreater(n.dividend_claim,0.)
