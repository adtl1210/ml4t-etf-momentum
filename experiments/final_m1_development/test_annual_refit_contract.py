import unittest
import numpy as np
import pandas as pd
from annual_refit_contract import training_rows,training_q80


class AnnualRefitTests(unittest.TestCase):
    def setUp(self):
        self.symbols=[f'S{i:02}' for i in range(20)]
        dates=pd.date_range('2018-01-31','2025-02-28',freq='ME')
        self.rows=pd.DataFrame([{'date':d,'entry_date':d+pd.Timedelta(days=1),
            'label_end':d+pd.offsets.MonthEnd(1)+pd.Timedelta(days=1),
            'symbol':s,'target':.01} for d in dates for s in self.symbols])
        self.vol=pd.DataFrame({'date':dates,'volatility':np.linspace(.1,.4,len(dates))})

    def test_refit_uses_only_completed_prior_labels(self):
        train=training_rows(self.rows,'2024-12-31',self.symbols)
        self.assertEqual(train.date.max(),pd.Timestamp('2024-10-31'))
        self.assertLess(train.label_end.max(),pd.Timestamp('2024-12-31'))
        altered=self.rows.copy();altered.loc[altered.date>='2024-11-01','target']=100.
        pd.testing.assert_frame_equal(train,training_rows(altered,'2024-12-31',self.symbols))

    def test_q80_ignores_future_and_rejects_missing(self):
        train=training_rows(self.rows,'2024-12-31',self.symbols)
        a=training_q80(self.vol,train,'2024-12-31')
        changed=self.vol.copy();changed.loc[changed.date>='2024-11-01','volatility']=999.
        self.assertEqual(a,training_q80(changed,train,'2024-12-31'))
        bad=self.vol.copy();bad.loc[bad.date.eq('2021-01-31'),'volatility']=np.nan
        with self.assertRaisesRegex(ValueError,'missing or invalid'):training_q80(bad,train,'2024-12-31')

    def test_bad_cutoff_and_universe_fail_closed(self):
        with self.assertRaises(ValueError):training_rows(self.rows,'2025-12-31',self.symbols)
        with self.assertRaises(ValueError):training_rows(self.rows,'2024-12-31',self.symbols[:-1])
