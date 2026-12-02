"""Synthetic cross-check of the existing restricted-dividend account engine.

No market input, adaptive trading result, or independent reproduction is implied.
"""
import sys
import unittest
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'final_20261202' / 'paydate_engine'))
from etfmom.backtest import MonthlyCashEngine
from recovery_ramp import target_achieved


class ExistingEngineReview(unittest.TestCase):
    def test_cap_and_cost_leave_buy_shortfall_after_95_percent(self):
        days = pd.bdate_range('2020-01-01', periods=7)
        daily = pd.DataFrame(dict(date=days, ticker='SPY', open=100., close=100.,
                                  distribution=0., adv20_shares=1_000_000.))
        engine = MonthlyCashEngine(daily, days[1], days[-1], {})
        result = engine.run({days[1]: {'SPY': .2}}, max_name_target=.2,
                            kill_switch=False, seed_previous_close=True,
                            expected_prior_session=days[0], liquidate_at_end=False)
        nav, trades = result['nav'], result['trades']
        self.assertEqual(int(nav.iloc[-1]['shares_SPY']), 199)
        self.assertEqual(len(trades), 1)
        self.assertAlmostEqual(float(trades.iloc[0]['cost']), 9.95)
        actual = {'SPY': 19900.}
        target = {'SPY': 20000.}
        self.assertTrue(target_achieved(target, actual, pending_target_buy=False))
        # The legacy engine still desires 200 shares and retries the residual.
        self.assertFalse(target_achieved(target, actual, pending_target_buy=True))
        self.assertTrue(all(nav.nav.sub(nav.cash + nav.sale_receivables +
                                      nav.distribution_receivables + nav.position_value).abs() < 1e-7))

    def test_volume_limit_retries_on_subsequent_sessions(self):
        days = pd.bdate_range('2020-01-01', periods=5)
        daily = pd.DataFrame(dict(date=days, ticker='SPY', open=100., close=100.,
                                  distribution=0., adv20_shares=100.))
        engine = MonthlyCashEngine(daily, days[1], days[-1], {})
        result = engine.run({days[1]: {'SPY': .2}}, max_name_target=.2,
                            kill_switch=False, seed_previous_close=True,
                            expected_prior_session=days[0], liquidate_at_end=False)
        self.assertEqual(result['trades']['shares'].tolist(), [1, 1, 1, 1])
        self.assertEqual(result['nav']['shares_SPY'].tolist(), [1, 2, 3, 4])

if __name__ == '__main__':
    unittest.main()
