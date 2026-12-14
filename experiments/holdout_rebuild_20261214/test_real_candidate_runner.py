"""Real runner tests are synthetic; they never access 2026 market data or network."""
import tempfile,unittest,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import exchange_calendars as xcals
from real_candidate_runner import standardize,reserve,verify_freeze,evaluate
from test_candidate import ChronologyTests,DummyModel

class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.model=self.base/'model';self.protocol=self.base/'setup'
        self.model.write_text('fake model');self.protocol.write_text('fake setup')
        h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
        self.record={'freeze_commit':'abc','freeze_tag':'candidate-test','model_sha256':h(self.model),'protocol_sha256':h(self.protocol),'q80':.2,'universe':[f'X{i:02d}' for i in range(20)],'independent_review_completed':False,'preparation_receipt_sha256':'fixture','manifest_sha256':'fixture','dev_panel_sha256':'fixture','old_receipt_sha256':'fixture','split_amendment_sha256':'fixture','acknowledgements':['2026_SPY_dividend_exposure','retrospective_universe','PIT_not_certified','DSR_trial_count_incomplete','single_operator']}
        self.git=lambda *a: '' if a[0]=='status' else 'abc'
    def test_valid_hashes_and_git(self):verify_freeze(self.record,model_path=self.model,protocol_path=self.protocol,git=self.git)
    def test_rejects_changed_model(self):
        self.model.write_text('changed')
        with self.assertRaisesRegex(ValueError,'hash mismatch'):verify_freeze(self.record,model_path=self.model,protocol_path=self.protocol,git=self.git)
    def test_rejects_dirty_tree(self):
        with self.assertRaisesRegex(ValueError,'dirty'):verify_freeze(self.record,model_path=self.model,protocol_path=self.protocol,git=lambda *a:' M file' if a[0]=='status' else 'abc')
    def test_reservation_is_exclusive(self):
        f=self.base/'access.json';d=self.base/'out';reserve(f,d,self.record)
        with self.assertRaises(FileExistsError):reserve(f,d,self.record)
    def test_missing_acknowledgement_rejected(self):
        self.record['acknowledgements']=[]
        with self.assertRaises(ValueError):verify_freeze(self.record,model_path=self.model,protocol_path=self.protocol,git=self.git)

class SyntheticFullTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ChronologyTests.setUpClass();cls.frame=ChronologyTests.frame;cls.names=ChronologyTests.names
        days=pd.DatetimeIndex(xcals.get_calendar('XNYS',start='2026-01-02',end='2026-11-30').sessions_in_range('2026-01-02','2026-11-30')).tz_localize(None)
        cls.daily=pd.DataFrame({'Open':100.,'High':101.,'Low':99.,'Close':100.5,'Volume':1_000_000.,'Dividends':0.,'Stock Splits':0.},index=days)
    def test_invalid_split_and_missing_session_fail_closed(self):
        d=self.daily.copy();d.iloc[1,d.columns.get_loc('Stock Splits')]=2.
        with self.assertRaisesRegex(ValueError,'split event'):standardize(d,'FAKE')
        with self.assertRaisesRegex(ValueError,'session gap'):standardize(self.daily.iloc[1:],'FAKE')
    def test_future_changes_do_not_change_january_decision(self):
        from signal_candidate import prepare
        baseline=prepare(self.frame,symbols=self.names,model=DummyModel(),q80=.2)
        changed=self.frame.copy();mask=changed.date>=pd.Timestamp('2026-08-03')
        changed.loc[mask,['open','close']]*=1.2
        after=prepare(changed,symbols=self.names,model=DummyModel(),q80=.2)
        date=pd.Timestamp('2026-01-30')
        self.assertEqual(baseline['model_decisions'][date],after['model_decisions'][date])
        self.assertEqual(baseline['rule_decisions'][date],after['rule_decisions'][date])
        self.assertEqual(baseline['market'][date],after['market'][date])
    def test_saved_model_accepts_synthetic_features(self):
        import lightgbm as lgb
        from signal_candidate import prepare
        model_path=Path(__file__).resolve().parents[2]/'results/holdout_rebuild_20261214/candidate_2026_lightgbm.txt'
        candidate=lgb.Booster(model_file=str(model_path))
        result=prepare(self.frame,symbols=self.names,model=candidate,q80=.20160156202721172)
        self.assertEqual(len(result['model_decisions']),11)
    def test_all_four_accounts_share_dates_and_fees(self):
        history=self.frame[self.frame.date<='2025-12-31'].copy()
        future=[g.copy() for _,g in self.frame[self.frame.date>='2026-01-02'].groupby('symbol')]
        accounts,metrics,scores,labels,ic=evaluate(history,future,symbols=self.names,model=DummyModel(),q80=.2)
        self.assertEqual(set(accounts),{'LightGBM_C','Rule_C','SPY','EqualWeight20'})
        self.assertEqual(len({tuple(x['nav'].date) for x in accounts.values()}),1)
        for account in accounts.values():
            trades=account['trades']
            self.assertTrue(np.allclose(trades.cost,trades.notional*.0005))
            self.assertTrue((account['nav'].cash>=-1e-7).all())
        self.assertEqual(len(metrics),4)
        self.assertEqual(labels.date.nunique(),10)
        self.assertTrue((labels.label_end<=pd.Timestamp('2026-11-30')).all())
        self.assertEqual(set(ic),{'model_score','rule_score'})
        self.assertTrue(all(x['sharpe_95_bootstrap'] is not None for x in metrics.values()))
if __name__=='__main__':unittest.main()
