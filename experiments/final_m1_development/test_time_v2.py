import unittest
import numpy as np
import pandas as pd
from cv_time_v2 import split_fold_v2
from time_metrics_v2 import metrics, risk_returns


class TimeConventionTests(unittest.TestCase):
    def test_return_intervals_exclude_initial_pseudo_return(self):
        nav = [100., 110., 99.]
        m = metrics(nav)
        self.assertEqual(m['return_count'], 2)
        self.assertAlmostEqual(m['cagr_252'], .99**126 - 1)
        self.assertAlmostEqual(m['daily_sharpe_252_cash0'], 0.)

    def test_risk_has_twenty_four_real_intervals(self):
        values = np.power(1.01, np.arange(25)) * 100
        self.assertEqual(len(risk_returns(values)), 24)
        self.assertTrue(np.allclose(risk_returns(values), .01))
        with self.assertRaises(ValueError): risk_returns(values[:-1])

    def test_fold_separation_and_last_period(self):
        dates = pd.date_range('2006-01-31','2013-12-31',freq='ME')
        data = pd.DataFrame([{'date':d,'entry_date':d+pd.Timedelta(days=1),
            'label_end':d+pd.offsets.MonthEnd(1)+pd.Timedelta(days=1),'symbol':s} for d in dates for s in ['A','B']])
        f = split_fold_v2(data, 2013)
        self.assertEqual(f['inner_validation'].date.nunique(), 24)
        self.assertEqual(f['risk_validation'].date.nunique(), 25)
        self.assertLess(f['inner_train'].label_end.max(), f['inner_validation'].date.min())
        self.assertLess(f['risk_fit'].label_end.max(), f['risk_validation'].date.min())
        self.assertLess(f['final_fit'].label_end.max(), f['outer'].date.min())
        self.assertLess(f['inner_validation'].date.max(), f['risk_validation'].date.min())
