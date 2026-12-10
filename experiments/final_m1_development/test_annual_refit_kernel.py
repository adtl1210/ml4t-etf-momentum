"""All observations in these tests are invented; no holdout data is read."""
import unittest
import numpy as np
import pandas as pd
from annual_refit_kernel import fit_fixed_candidate


class AnnualFitKernelTests(unittest.TestCase):
    def setUp(self):
        self.symbols = [f'S{i:02}' for i in range(20)]
        self.cols = [f'f{i:02}' for i in range(20)]
        dates = pd.date_range('2020-01-31', '2025-02-28', freq='ME')
        self.vol = pd.DataFrame({'date': dates, 'volatility': np.linspace(.1, .3, len(dates))})
        self.frame = pd.DataFrame([
            {'date': d, 'entry_date': d + pd.Timedelta(days=1),
             'label_end': d + pd.offsets.MonthEnd(1) + pd.Timedelta(days=1),
             'symbol': s, 'target': .001 * i + .00001 * j,
             **{col: float(i + j + k) for k, col in enumerate(self.cols)}}
            for i, d in enumerate(dates) for j, s in enumerate(self.symbols)])

    def fit(self, frame, vol=None):
        return fit_fixed_candidate(frame, self.vol if vol is None else vol,
                                   decision_date='2024-12-31', symbols=self.symbols, features=self.cols)

    def test_later_information_does_not_change_model(self):
        model, receipt = self.fit(self.frame)
        changed = self.frame.copy()
        mask = changed.date >= '2024-11-01'
        changed.loc[mask, ['target', *self.cols]] = 99999.
        changed_vol = self.vol.copy()
        changed_vol.loc[changed_vol.date >= '2024-11-01', 'volatility'] = 99999.
        other, other_receipt = self.fit(changed, changed_vol)
        self.assertEqual(receipt, other_receipt)
        self.assertLess(pd.Timestamp(receipt['last_label_end']), pd.Timestamp('2024-12-31'))
        np.testing.assert_array_equal(model.predict(self.frame[self.cols].head(20)),
                                      other.predict(self.frame[self.cols].head(20)))

    def test_missing_historical_symbol_fails(self):
        frame = self.frame.drop(self.frame[(self.frame.date == '2021-01-31') & (self.frame.symbol == 'S00')].index)
        with self.assertRaisesRegex(ValueError, 'incomplete eligible'):
            self.fit(frame)

    def test_wrong_features_or_infinity_fails(self):
        with self.assertRaisesRegex(ValueError, '20 unique'):
            fit_fixed_candidate(self.frame, self.vol, decision_date='2024-12-31', symbols=self.symbols, features=self.cols[:-1])
        changed = self.frame.copy()
        changed.loc[0, self.cols[0]] = np.inf
        with self.assertRaisesRegex(ValueError, 'infinite'):
            self.fit(changed)


if __name__ == '__main__':
    unittest.main()
