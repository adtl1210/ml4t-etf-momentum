import unittest
import pandas as pd
from synthetic_2024_account import fixture, run_fixture, simulate


class Synthetic2024AccountTests(unittest.TestCase):
    def test_next_open_sale_and_conservative_t1_cash_release(self):
        result = run_fixture()
        trades = result['trades']
        sell = trades[trades.side.eq('SELL')].iloc[0]
        self.assertEqual(sell.date, pd.Timestamp('2024-06-03'))
        nav = result['nav'].set_index('date')
        self.assertGreater(nav.loc[pd.Timestamp('2024-06-03'),'receivables'],0)
        self.assertGreater(nav.loc[pd.Timestamp('2024-06-04'),'receivables'],0)
        self.assertEqual(nav.loc[pd.Timestamp('2024-06-05'),'receivables'],0)
        self.assertGreater(nav.loc[pd.Timestamp('2024-06-05'),'cash'],nav.loc[pd.Timestamp('2024-06-04'),'cash'])
        self.assertGreater(nav.iloc[-1]['shares_SPY'],0)  # terminal mark, no forced sale

    def test_only_builtin_invented_bars_are_allowed(self):
        bars, decisions, market = fixture()
        bars.loc[0,'close'] = 101.
        with self.assertRaisesRegex(ValueError,'real data refused'):
            simulate(bars, decisions, market, development=True)
