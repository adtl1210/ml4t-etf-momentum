import unittest
import pandas as pd
from prepare_2023_lightgbm_candidate import DECISION, opening_multiplier, split_asof


class PreparationTests(unittest.TestCase):
    def test_gate_strict_boundary_and_invalid(self):
        self.assertEqual(opening_multiplier(.20,.20),1.)
        self.assertEqual(opening_multiplier(.21,.20),.5)
        with self.assertRaises(ValueError): opening_multiplier(float('nan'),.2)

    def test_asof_uses_distinct_chronological_windows(self):
        dates=pd.date_range('2006-01-31','2023-10-31',freq='ME')
        data=pd.DataFrame([{'date':d,'entry_date':d+pd.Timedelta(days=1),
            'label_end':d+pd.offsets.MonthEnd(1)+pd.Timedelta(days=1),'symbol':'A'} for d in dates])
        parts=split_asof(data,DECISION)
        self.assertEqual(parts['tune'].date.nunique(),24)
        self.assertEqual(parts['risk'].date.nunique(),25)
        self.assertLess(parts['train'].label_end.max(),parts['tune'].date.min())
        self.assertLess(parts['risk_fit'].label_end.max(),parts['risk'].date.min())
        self.assertLess(parts['final_fit'].label_end.max(),DECISION)
        with self.assertRaises(ValueError): split_asof(data,pd.Timestamp('2024-01-01'))
