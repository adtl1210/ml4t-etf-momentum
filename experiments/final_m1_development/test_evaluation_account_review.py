"""Only synthetic observations; this test cannot authorize holdout access."""
import unittest
import pandas as pd
from synthetic_holdout_boundaries import fixture, simulate as reference
from evaluation_account_review import simulate
from test_development_account import paydate_engine_class


class EvaluationAccountTests(unittest.TestCase):
 def inputs(self, scenario='normal'):
  bars, decisions, market=fixture(scenario)
  bars['split']=0.
  return bars,decisions,market

 def test_strategy_matches_reviewed_fixture_through_year_boundary(self):
  for scenario in ('normal','crash'):
   bars,decisions,market=self.inputs(scenario)
   got=simulate(bars,decisions,market)
   ref=reference(bars.drop(columns='split'),decisions,market,scenario=scenario,development=True)
   for key in ('nav','trades'):pd.testing.assert_frame_equal(got[key],ref[key])
   self.assertEqual(got['events'],ref['events'])

 def test_benchmarks_do_not_apply_strategy_kill_switch(self):
  bars,decisions,market=self.inputs('crash')
  spy={d:{'SPY':1.} for d in decisions}
  out=simulate(bars,spy,market,benchmark='SPY_buyhold')
  self.assertFalse(any(event['hard_stop'] for event in out['events']))
  self.assertTrue(out['trades'].side.eq('BUY').all())
  self.assertGreater(out['nav'].iloc[-1]['shares_SPY'],0.)
  self.assertGreater(out['nav'].iloc[-1]['dividend_claim'],0.)

 def test_spy_unfilled_initial_order_does_not_buy_on_later_drop(self):
  bars,decisions,market=self.inputs()
  days=sorted(bars.date.unique())
  mask=bars.ticker.eq('SPY') & bars.date.ge(days[4])
  bars.loc[mask,['open','close']]=40.
  result=simulate(bars,{d:{'SPY':1.} for d in decisions},market,benchmark='SPY_buyhold')
  buys=result['trades'][result['trades'].side.eq('BUY')]
  self.assertEqual(len(buys),1)
  self.assertEqual(buys.date.iloc[0],days[1])

 def test_spy_benchmark_matches_previous_cash_engine(self):
  bars,decisions,market=self.inputs()
  days=sorted(bars.date.unique())
  new=simulate(bars,{d:{'SPY':1.} for d in decisions},market,benchmark='SPY_buyhold')
  old=paydate_engine_class()(bars,days[1],days[-1],{})
  result=old.run({days[1]:{'SPY':1.}},per_leg_bps=5.,kill_switch=False,max_name_target=1.,
                 seed_previous_close=True,expected_prior_session=days[0],liquidate_at_end=False)
  a=new['nav'].iloc[1:].reset_index(drop=True);b=result['nav'].reset_index(drop=True)
  for left,right in [('nav','nav'),('cash','cash'),('receivables','sale_receivables'),
                     ('dividend_claim','distribution_receivables'),('position_value','position_value')]:
   pd.testing.assert_series_equal(a[left],b[right],check_names=False,atol=1e-8,rtol=1e-12)
  self.assertEqual(new['trades'][['date','ticker','side','shares']].to_dict('records'),
                   result['trades'][['date','ticker','side','shares']].to_dict('records'))

 def test_equal_weight_matches_previous_cash_engine(self):
  bars,decisions,market=self.inputs()
  one=bars[bars.ticker.eq('SPY')]
  bars=pd.concat([one.assign(ticker=f'Z{i:02}') for i in range(20)],ignore_index=True)
  names=sorted(bars.ticker.unique());days=pd.DatetimeIndex(sorted(bars.date.unique()))
  signals={d:{s:.05 for s in names} for d in decisions}
  new=simulate(bars,signals,market,benchmark='EqualWeight20_monthly')
  entries={days[days.get_loc(d)+1]:weights for d,weights in signals.items() if days.get_loc(d)+1<len(days)}
  old=paydate_engine_class()(bars,days[1],days[-1],{})
  result=old.run(entries,per_leg_bps=5.,kill_switch=False,max_name_target=.05,
                 seed_previous_close=True,expected_prior_session=days[0],liquidate_at_end=False)
  a=new['nav'].iloc[1:].reset_index(drop=True);b=result['nav'].reset_index(drop=True)
  for left,right in [('nav','nav'),('cash','cash'),('receivables','sale_receivables'),
                     ('dividend_claim','distribution_receivables'),('position_value','position_value')]:
   pd.testing.assert_series_equal(a[left],b[right],check_names=False,atol=1e-8,rtol=1e-12)
  self.assertEqual(new['trades'][['date','ticker','side','shares']].to_dict('records'),
                   result['trades'][['date','ticker','side','shares']].to_dict('records'))

 def test_bad_split_or_session_rejected(self):
  bars,decisions,market=self.inputs()
  bars.loc[0,'split']=2.
  with self.assertRaisesRegex(ValueError,'split'):simulate(bars,decisions,market)
  bars,decisions,market=self.inputs()
  bars=bars[bars.date.ne(pd.Timestamp('2024-03-01'))]
  with self.assertRaisesRegex(ValueError,'exchange sessions'):simulate(bars,decisions,market)

 def test_equal_weight_twenty_and_cash_reserve(self):
  bars,decisions,market=self.inputs()
  one=bars[bars.ticker.eq('SPY')]
  bars=pd.concat([one.assign(ticker=f'Z{i:02}') for i in range(20)],ignore_index=True)
  names=sorted(bars.ticker.unique())
  decisions={d:{s:.05 for s in names} for d in decisions}
  out=simulate(bars,decisions,market,benchmark='EqualWeight20_monthly')
  self.assertEqual(len(out['trades'].ticker.unique()),20)
  self.assertTrue((out['nav'].cash>=-1e-7).all())
  self.assertGreater(out['nav'].iloc[-1]['dividend_claim'],0.)


if __name__ == '__main__':unittest.main()
