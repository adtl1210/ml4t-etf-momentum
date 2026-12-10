import unittest
import numpy as np
import pandas as pd
from prospective_signal_kernel import targets_at_decision


class DummyPredictor:
    def predict(self, frame): return frame['f0'].to_numpy()


class ProspectiveKernelTests(unittest.TestCase):
    def setUp(self):
        self.symbols=[f'S{i:02}' for i in range(20)]
        self.features=[f'f{i}' for i in range(20)]
        self.now=pd.Timestamp('2023-12-29T21:00:00Z')
        self.frame=pd.DataFrame([{'symbol':s,'available_at':'2023-12-29T21:00:00Z',
                                  'liquidity63':10_000_000,**{f:1. for f in self.features}}
                                 for s in self.symbols])
    def run_kernel(self, frame):
        return targets_at_decision(frame,symbols=self.symbols,feature_columns=self.features,
                                   decision_time=self.now,predictor=DummyPredictor())

    def test_ties_liquidity_and_cash(self):
        self.frame.loc[self.frame.symbol.eq('S00'),'liquidity63']=1.
        self.frame.loc[self.frame.symbol.eq('S01'),'f0']=-1.
        self.assertEqual(list(self.run_kernel(self.frame)),['S02','S03','S04','S05','S06'])
        self.frame['f0']=-1.
        self.assertEqual(self.run_kernel(self.frame),{})

    def test_future_availability_and_incomplete_features_fail_closed(self):
        self.frame.loc[0,'available_at']='2023-12-29T21:00:01Z'
        with self.assertRaisesRegex(ValueError,'not available'): self.run_kernel(self.frame)
        self.frame.loc[0,'available_at']='2023-12-29T21:00:00Z'
        self.frame.loc[1,'f1']=np.nan
        with self.assertRaisesRegex(ValueError,'invalid features'): self.run_kernel(self.frame)

    def test_missing_or_duplicate_assets_rejected(self):
        with self.assertRaises(ValueError): self.run_kernel(self.frame.iloc[:-1])
        self.frame.loc[1,'symbol']=self.frame.loc[0,'symbol']
        with self.assertRaises(ValueError): self.run_kernel(self.frame)

    def test_wrong_feature_order_and_naive_timestamp_rejected(self):
        class BadOrder(DummyPredictor):
            def feature_name(self): return list(reversed(self_features))
        self_features=self.features
        with self.assertRaisesRegex(ValueError,'feature order'):
            targets_at_decision(self.frame,symbols=self.symbols,feature_columns=self.features,
                                decision_time=self.now,predictor=BadOrder())
        self.frame.loc[0,'available_at']='2023-12-29T21:00:00'
        with self.assertRaises(ValueError): self.run_kernel(self.frame)
