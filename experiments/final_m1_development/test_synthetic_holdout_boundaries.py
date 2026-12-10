import unittest
import pandas as pd
from synthetic_holdout_boundaries import fixture, run_fixture, simulate


class SyntheticBoundaryTests(unittest.TestCase):
    def test_opening_boundary_continuous_account_and_no_terminal_sale(self):
        result=run_fixture('normal'); nav=result['nav'].set_index('date'); trades=result['trades']
        self.assertEqual(nav.index.min(),pd.Timestamp('2023-12-29'))
        self.assertEqual(nav.index.max(),pd.Timestamp('2025-12-31'))
        self.assertEqual(nav.iloc[0].cash,100000.)
        self.assertEqual(nav.iloc[0].position_value,0.)
        self.assertEqual(trades.iloc[0].date,pd.Timestamp('2024-01-02'))
        self.assertGreater(nav.loc['2024-12-31','position_value'],0)
        self.assertGreater(nav.loc['2025-01-02','position_value'],0)
        self.assertGreater(nav.iloc[-1].position_value,0)
        self.assertFalse(((trades.date==pd.Timestamp('2025-12-31')) & (trades.side=='SELL')).any())

    def test_dividend_claim_does_not_increase_cash(self):
        nav=run_fixture('normal')['nav'].set_index('date')
        self.assertGreater(nav.loc['2024-06-14','dividend_claim'],0)
        self.assertEqual(nav.loc['2024-06-14','cash'],nav.loc['2024-06-13','cash'])
        error=(nav.nav-nav.cash-nav.receivables-nav.dividend_claim-nav.position_value).abs().max()
        self.assertLess(error,1e-6)

    def test_hard_stop_persists_and_unsettled_lots_sell_later(self):
        result=run_fixture('crash');events=result['events'];trades=result['trades']
        stopped=next(e for e in events if e['hard_stop'])
        self.assertEqual(stopped['date'],pd.Timestamp('2024-07-01'))
        self.assertTrue(all(e['hard_stop'] for e in events if e['date']>=stopped['date']))
        self.assertFalse(((trades.date>stopped['date']) & (trades.side=='BUY')).any())
        self.assertTrue(((trades.date==pd.Timestamp('2024-07-02')) & (trades.side=='SELL')).any())
        self.assertTrue(((trades.date==pd.Timestamp('2024-07-03')) & (trades.side=='SELL')).any())
        self.assertEqual(result['nav'].iloc[-1].position_value,0.)

    def test_refuses_modified_or_real_data(self):
        bars,decisions,market=fixture('normal')
        bars.loc[0,'close']=101.
        with self.assertRaisesRegex(ValueError,'real data refused'):
            simulate(bars,decisions,market,scenario='normal',development=True)

    def test_later_synthetic_crash_does_not_change_earlier_history(self):
        normal=run_fixture('normal'); crash=run_fixture('crash')
        cutoff=pd.Timestamp('2024-07-01')
        pd.testing.assert_frame_equal(normal['nav'][normal['nav'].date<cutoff].reset_index(drop=True),
                                      crash['nav'][crash['nav'].date<cutoff].reset_index(drop=True),
                                      check_dtype=False,check_exact=True)
        pd.testing.assert_frame_equal(normal['trades'][normal['trades'].date<cutoff].reset_index(drop=True),
                                      crash['trades'][crash['trades'].date<cutoff].reset_index(drop=True),
                                      check_dtype=False,check_exact=True)
