import unittest
import importlib.util
import sys
from pathlib import Path
import pandas as pd


def paydate_engine_class():
 # Use a distinct package name: another test may already import src/etfmom.
 root = Path(__file__).resolve().parents[1]/'final_20261202'/'paydate_engine'/'etfmom'
 name = '_test_paydate_etfmom'
 if name not in sys.modules:
  spec = importlib.util.spec_from_file_location(name, root/'__init__.py', submodule_search_locations=[str(root)])
  module = importlib.util.module_from_spec(spec)
  sys.modules[name] = module
  spec.loader.exec_module(module)
 return importlib.import_module(name + '.backtest').MonthlyCashEngine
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

class RestrictedEngineParityTests(unittest.TestCase):
 def test_equal_weights_fees_and_restricted_dividends_in_calm_fixture(self):
  MonthlyCashEngine = paydate_engine_class()
  days,bars,market,decisions=fixture()
  bars.loc[bars.date.eq(days[3]),'distribution']=1.
  new=development_simulate(bars,decisions,market,development=True)
  prior=days[0];first=days[1];end=days[-1]
  old=MonthlyCashEngine(bars,first,end,{})
  baseline=old.run({first:decisions[prior]},per_leg_bps=5.,kill_switch=False,max_name_target=.2,
                   seed_previous_close=True,expected_prior_session=prior,liquidate_at_end=False)
  a=new['nav'].iloc[1:].reset_index(drop=True);b=baseline['nav'].reset_index(drop=True)
  for left,right in [('nav','nav'),('cash','cash'),('receivables','sale_receivables'),
                     ('dividend_claim','distribution_receivables'),('position_value','position_value')]:
   pd.testing.assert_series_equal(a[left],b[right],check_names=False,atol=1e-8,rtol=1e-12)
  self.assertEqual(new['trades'][['date','ticker','side','shares']].to_dict('records'),
                   baseline['trades'][['date','ticker','side','shares']].to_dict('records'))

 def test_partial_fills_and_rebalancing_parity_in_calm_fixture(self):
  MonthlyCashEngine = paydate_engine_class()
  days=pd.bdate_range('2019-01-31','2019-03-08');names=['SPY','A','B','C','D'];rows=[]
  for i,d in enumerate(days):
   for j,s in enumerate(names):
    price=100.+.10*i+.2*j
    rows.append({'date':d,'ticker':s,'open':price,'close':price,'distribution':1. if i==10 else 0.,'adv20_shares':3000.})
  bars=pd.DataFrame(rows);market={d:{'vol':.1,'q80':.2,'above_ma200':True,'mom63_positive':True} for d in days}
  first_weights={s:.2 for s in names};second_weights={s:.2 for s in names if s!='D'}
  decisions={days[0]:first_weights,pd.Timestamp('2019-02-28'):second_weights}
  a=development_simulate(bars,decisions,market,development=True)
  b=MonthlyCashEngine(bars,days[1],days[-1],{}).run({days[1]:first_weights,pd.Timestamp('2019-03-01'):second_weights},per_leg_bps=5.,kill_switch=False,max_name_target=.2,seed_previous_close=True,expected_prior_session=days[0],liquidate_at_end=False)
  an=a['nav'].iloc[1:].reset_index(drop=True);bn=b['nav'].reset_index(drop=True)
  for left,right in [('nav','nav'),('cash','cash'),('receivables','sale_receivables'),('dividend_claim','distribution_receivables')]:
   pd.testing.assert_series_equal(an[left],bn[right],check_names=False,atol=1e-8,rtol=1e-12)
  self.assertEqual(a['trades'][['date','ticker','side','shares']].to_dict('records'),b['trades'][['date','ticker','side','shares']].to_dict('records'))
