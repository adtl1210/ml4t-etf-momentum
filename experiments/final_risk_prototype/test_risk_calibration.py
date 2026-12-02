import unittest
from unittest.mock import patch
from math import nan
from risk_calibration import CandidateResult, score, select, thresholds, validate_months, normalized_turnover, target_controls, fit_vol_q80, fit_vol_q80_dated, NoBuyState, no_buy_step

MONTHS = tuple(f'{year}-{month:02}' for year in (2018, 2019) for month in range(1, 13))
SHIFTED = tuple(f'{year}-{month:02}' for year in (2019, 2020) for month in range(1, 13))
def result(returns, turnover=1, months=MONTHS):
    return CandidateResult(months, returns, turnover)

class CalibrationTests(unittest.TestCase):
    def test_thresholds_and_strict_regime_boundary(self):
        self.assertEqual(thresholds('B', .2, .2), (.04, .08, .12))
        self.assertEqual(thresholds('B', .2001, .2), (.06, .12, .18))
        for name in ('A', 'B', 'C'):
            for vol in (.1, .3):
                a, b, c = thresholds(name, vol, .2)
                self.assertTrue(0 < a < b < c < .20)
        with self.assertRaises(ValueError):
            thresholds('A', nan, .2)

    def test_sharpe_and_invalid(self):
        self.assertIsNone(score(result((.01,)*24), MONTHS))
        self.assertIsNone(score(result((.01,)*23), MONTHS))
        self.assertIsNone(score(result((nan,)*24), MONTHS))
        self.assertIsNone(score(result((-1.01,)*24), MONTHS))
        self.assertIsNone(score(result((.01,.02)*12, months=SHIFTED), MONTHS))
        self.assertIsNotNone(score(result((.01, .02)*12), MONTHS))

    def test_calendar_and_common_window(self):
        self.assertTrue(validate_months(MONTHS))
        self.assertFalse(validate_months(MONTHS[:-1]))
        self.assertFalse(validate_months(MONTHS[:3] + (MONTHS[2],) + MONTHS[4:]))
        self.assertFalse(validate_months(('bad-date',) + MONTHS[1:]))
        good = result((.01,.02)*12)
        shifted = result((.02,.03)*12, months=SHIFTED)
        self.assertEqual(select({'A':good, 'B':good, 'C':shifted}, MONTHS), ('A','ordered_tie'))
        with self.assertRaises(ValueError):
            select({'A':good, 'B':good, 'C':good}, MONTHS[:-1])

    def test_fit_q80_uses_linear_quantile_and_rejects_missing(self):
        self.assertAlmostEqual(fit_vol_q80(tuple(range(24))), 18.4)
        self.assertEqual(fit_vol_q80((.2,)*24), .2)
        with self.assertRaises(ValueError):
            fit_vol_q80((.2,)*23)
        with self.assertRaises(ValueError):
            fit_vol_q80((.2,)*23 + (nan,))
        with self.assertRaises(ValueError):
            fit_vol_q80((.2,)*23 + (-1.,))

    def test_dated_q80_rejects_future_duplicates_and_incomplete(self):
        rows = tuple((f'{year}-{month:02}-28', float((year-2018)*12 + month))
                     for year in (2018, 2019) for month in range(1, 13))
        self.assertAlmostEqual(fit_vol_q80_dated(rows, '2019-12-31', '2020-01-01'), 19.4)
        with self.assertRaises(ValueError):
            fit_vol_q80_dated(rows[:-1], '2019-12-31', '2020-01-01')
        with self.assertRaises(ValueError):
            fit_vol_q80_dated(rows[:-1] + (('2020-01-28', 1.),), '2019-12-31', '2020-01-01')
        with self.assertRaises(ValueError):
            fit_vol_q80_dated(rows[:-1] + (rows[-2],), '2019-12-31', '2020-01-01')
        with self.assertRaises(ValueError):
            fit_vol_q80_dated(rows, '2020-01-01', '2020-01-01')

    def test_no_buy_trigger_threshold_shift_and_cooldown(self):
        opts = dict(is_month_end=False, spy_above_ma200=True, spy_mom63_positive=True)
        state, released = no_buy_step(NoBuyState(), decision_date='2018-01-31',
                                      drawdown=.14, no_buy_threshold=.12, **opts)
        self.assertEqual(state.trigger_date, '2018-01-31')
        self.assertFalse(released)
        state, released = no_buy_step(state, decision_date='2018-03-30', drawdown=.14,
                                      no_buy_threshold=.18, is_month_end=True,
                                      spy_above_ma200=True, spy_mom63_positive=True)
        self.assertFalse(released)
        self.assertEqual(state.trigger_date, '2018-01-31')
        state, released = no_buy_step(state, decision_date='2018-04-30', drawdown=.14,
                                      no_buy_threshold=.18, is_month_end=True,
                                      spy_above_ma200=True, spy_mom63_positive=True)
        self.assertTrue(released)
        self.assertIsNone(state.trigger_date)
        state, released = no_buy_step(state, decision_date='2018-05-31', drawdown=.14,
                                      no_buy_threshold=.12, **opts)
        self.assertEqual(state.trigger_date, '2018-05-31')
        state, released = no_buy_step(state, decision_date='2018-06-01', drawdown=.20,
                                      no_buy_threshold=.12, **opts)
        self.assertTrue(state.hard_stopped)
        state, released = no_buy_step(state, decision_date='2018-12-31', drawdown=.01,
                                      no_buy_threshold=.18, is_month_end=True,
                                      spy_above_ma200=True, spy_mom63_positive=True)
        self.assertTrue(state.hard_stopped)
        self.assertFalse(released)

    def test_target_controls_and_buy_prohibition(self):
        self.assertEqual(target_controls(high_vol=True, reduced=True, recovery_multiplier=.25,
                                         no_buy=False, hard_stop=False), (.0625, True))
        self.assertEqual(target_controls(high_vol=True, reduced=True, recovery_multiplier=1.,
                                         no_buy=True, hard_stop=False), (.25, False))
        self.assertEqual(target_controls(high_vol=False, reduced=False, recovery_multiplier=1.,
                                         no_buy=False, hard_stop=True), (0., False))
        with self.assertRaises(ValueError):
            target_controls(high_vol=False, reduced=False, recovery_multiplier=.7,
                            no_buy=False, hard_stop=False)

    def test_turnover_uses_all_absolute_fills_and_daily_mean_nav(self):
        days = ('2018-01-02', '2018-01-03')
        nav = {days[0]: 90000., days[1]: 110000.}
        self.assertEqual(normalized_turnover(days, nav, ((days[0], 120000.), (days[1], 80000.))), 2.0)
        self.assertEqual(normalized_turnover(days, nav, ()), 0.0)
        with self.assertRaises(ValueError):
            normalized_turnover(days, {days[0]: 90000.}, ())
        with self.assertRaises(ValueError):
            normalized_turnover(days, nav, ((days[1], -1.),))
        with self.assertRaises(ValueError):
            normalized_turnover(days, nav, (('2020-01-01', 1.),))
        with self.assertRaises(ValueError):
            normalized_turnover(days, {days[0]: 0., days[1]: 1.}, ())

    def test_tolerance_is_relative_to_best(self):
        candidates = {'A': result((.01, .02)*12, 3),
                      'B': result((.01, .02)*12, 1.0),
                      'C': result((.01, .02)*12, 1.0000005)}
        with patch('risk_calibration.score', side_effect=[1.0, 1.0000015, 1.000001]):
            self.assertEqual(select(candidates, MONTHS), ('B', 'ordered_tie'))
        candidates['C'] = result((.01, .02)*12, 1.000002)
        with patch('risk_calibration.score', side_effect=[1.0, 1.0000015, 1.000001]):
            self.assertEqual(select(candidates, MONTHS), ('B', 'lower_turnover'))
        with patch('risk_calibration.score', side_effect=[1.0, 1.000002, 1.0000005]):
            self.assertEqual(select(candidates, MONTHS), ('B', 'highest_sharpe'))

    def test_highest_tie_and_invalid_fallback(self):
        low = result((-.01, .02)*12, 3)
        high = result((.01, .02)*12, 2)
        self.assertEqual(select({'A':low,'B':high,'C':low}, MONTHS), ('B','highest_sharpe'))
        self.assertEqual(select({'A':low,'B':high,'C':result(high.monthly_returns,1)}, MONTHS), ('C','lower_turnover'))
        self.assertEqual(select({'A':low,'B':high,'C':high}, MONTHS), ('B','ordered_tie'))
        invalid = result((0.,)*24)
        self.assertEqual(select({k:invalid for k in 'ABC'}, MONTHS), ('A','fallback_no_valid_sharpe'))

if __name__ == '__main__':
    unittest.main()
