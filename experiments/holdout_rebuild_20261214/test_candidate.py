"""Tests use invented prices only; never reads candidate holdout data."""
import unittest
import numpy as np
import pandas as pd
import exchange_calendars as xcals
from prepare_candidate import build_training
from signal_candidate import prepare

class DummyModel:
    def feature_name(self):
        from build_diagnostic import FEATURES
        return FEATURES
    def predict(self,df):return np.arange(len(df),dtype=float)/10000+.01

class ChronologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        names=['SPY','IWM']+[f'F{i:02d}' for i in range(18)]
        days=pd.DatetimeIndex(xcals.get_calendar('XNYS',start='2023-01-03',end='2026-11-30').sessions_in_range('2023-01-03','2026-11-30')).tz_localize(None)
        rows=[]
        for k,d in enumerate(days):
            for j,n in enumerate(names):
                p=100+j+0.02*k+1.5*np.sin(k/31+j/8)
                rows.append((d,n,p,p+.02,1_000_000,0.,0.,0.,0.))
        cls.names=names;cls.frame=pd.DataFrame(rows,columns=['date','symbol','open','close','volume','dividend','capital_gain','split','cash_rate'])
    def test_training_refuses_any_2026_row(self):
        with self.assertRaisesRegex(ValueError,'future input forbidden'):
            build_training(self.frame,self.names)
    def test_candidate_signals_and_rule_are_bounded(self):
        out=prepare(self.frame,symbols=self.names,model=DummyModel(),q80=.2)
        self.assertEqual(min(out['model_decisions']),pd.Timestamp('2025-12-31'))
        self.assertEqual(max(out['model_decisions']),pd.Timestamp('2026-10-30'))
        self.assertEqual(len(out['model_decisions']),11)
        self.assertEqual(set(out['model_decisions']),set(out['rule_decisions']))
        self.assertTrue(all(len(v)<=5 and sum(v.values())<=1.000001 for v in out['rule_decisions'].values()))
        self.assertTrue(all(x['q80']==.2 for x in out['market'].values()))
    def test_future_row_rejected(self):
        extra=self.frame.iloc[-20:].copy();extra['date']=pd.Timestamp('2026-12-01')
        with self.assertRaisesRegex(ValueError,'future data forbidden'):
            prepare(pd.concat([self.frame,extra]),symbols=self.names,model=DummyModel(),q80=.2)
    def test_split_rejected(self):
        p=self.frame.copy();p.loc[p.index[-1],'split']=2.
        with self.assertRaisesRegex(ValueError,'split'):
            prepare(p,symbols=self.names,model=DummyModel(),q80=.2)
if __name__=='__main__':unittest.main()

class AccountIntegrationTests(ChronologyTests):
    def test_real_run_is_disabled(self):
        from synthetic_runner import run_rehearsal
        with self.assertRaisesRegex(ValueError,'synthetic rehearsal only'):
            run_rehearsal(self.frame,symbols=self.names,model=DummyModel(),q80=.2)
    def test_four_accounts_have_matching_calendar(self):
        from synthetic_runner import run_rehearsal
        accounts,metrics=run_rehearsal(self.frame,symbols=self.names,model=DummyModel(),q80=.2,synthetic=True)
        self.assertEqual(set(accounts),{'LightGBM_C','Rule_C','SPY','EqualWeight20'})
        self.assertEqual(len({len(x['nav']) for x in accounts.values()}),1)
        self.assertTrue(all(len(x['trades'])>0 for x in accounts.values()))
        self.assertEqual(len(metrics),4)
