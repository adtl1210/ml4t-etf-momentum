"""Invented observations only; no real holdout input."""
import unittest
import numpy as np
import pandas as pd
import exchange_calendars as xcals
from annual_labels_kernel import completed_monthly_labels


class AnnualLabelsKernelTests(unittest.TestCase):
    def setUp(self):
        self.symbols = [f'S{i:02}' for i in range(20)]
        cal = xcals.get_calendar('XNYS', start='2023-01-01', end='2025-02-01')
        days = pd.DatetimeIndex(cal.sessions_in_range('2023-01-03', '2025-01-31')).tz_localize(None)
        self.frame = pd.DataFrame([{'date': d, 'symbol': s, 'open': 100.,
             'dividend': 0., 'capital_gain': 0., 'split': 0., 'cash_rate': 0.}
             for d in days for s in self.symbols])

    def labels(self, frame):
        return completed_monthly_labels(frame, decision_date='2024-12-31', symbols=self.symbols)

    def test_asof_excludes_future_and_incomplete_labels(self):
        a = self.labels(self.frame)
        changed = self.frame.copy()
        changed.loc[changed.date > '2024-12-31', ['open', 'dividend']] = 99999.
        pd.testing.assert_frame_equal(a, self.labels(changed))
        self.assertLess(a.label_end.max(), pd.Timestamp('2024-12-31'))
        self.assertEqual(a.date.max(), pd.Timestamp('2024-10-31'))
        self.assertTrue(a.target.eq(0).all())

    def test_open_boundary_and_distribution(self):
        frame = self.frame.copy()
        # January 2024 decision -> Feb 1 entry -> Mar 1 exit.
        frame.loc[frame.date.eq('2024-02-01'), 'dividend'] = 2.
        frame.loc[frame.date.eq('2024-03-01'), 'dividend'] = 3.
        result = self.labels(frame)
        row = result[(result.date == '2024-01-31') & (result.symbol == 'S00')].iloc[0]
        self.assertEqual(row.entry_date, pd.Timestamp('2024-02-01'))
        self.assertEqual(row.label_end, pd.Timestamp('2024-03-01'))
        self.assertAlmostEqual(row.target, .03)

    def test_split_and_missing_session_fail_closed(self):
        split = self.frame.copy()
        split.loc[0, 'split'] = 2.
        with self.assertRaisesRegex(ValueError, 'split events'):
            self.labels(split)
        missing = self.frame[~self.frame.date.eq('2024-03-01')]
        with self.assertRaisesRegex(ValueError, 'exchange session'):
            self.labels(missing)
        missing = self.frame.drop(self.frame.index[0])
        with self.assertRaisesRegex(ValueError, 'cross section'):
            self.labels(missing)


if __name__ == '__main__':
    unittest.main()
