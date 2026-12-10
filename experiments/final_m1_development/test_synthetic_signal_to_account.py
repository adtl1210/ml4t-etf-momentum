"""Exercise the signal interface and account together with invented values only."""
import unittest
import pandas as pd
from prospective_signal_kernel import targets_at_decision
from synthetic_holdout_boundaries import fixture,simulate


class DummyPredictor:
    def predict(self,frame):return frame['f0'].to_numpy()


class SyntheticIntegrationTest(unittest.TestCase):
    def test_signal_targets_feed_continuous_fixture_account(self):
        bars, expected, market=fixture('normal')
        selected=['A','B','C','D','SPY']
        symbols=selected+[f'Z{i:02}' for i in range(15)]
        features=[f'f{i}' for i in range(20)]
        actual={}
        for day in expected:
            when=pd.Timestamp(day).tz_localize('America/New_York')+pd.Timedelta(hours=16)
            data=pd.DataFrame([{'symbol':s,'available_at':when.isoformat(),'liquidity63':10_000_000,
                                **{f:(1. if s in selected else -1.) for f in features}}
                               for s in symbols])
            actual[day]=targets_at_decision(data,symbols=symbols,feature_columns=features,
                                            decision_time=when,predictor=DummyPredictor())
        self.assertEqual(actual,expected)
        out=simulate(bars,actual,market,scenario='normal',development=True)
        self.assertEqual(out['nav'].date.iloc[0],pd.Timestamp('2023-12-29'))
        self.assertEqual(out['nav'].date.iloc[-1],pd.Timestamp('2025-12-31'))
        self.assertGreater(out['nav'].position_value.iloc[-1],0.)
