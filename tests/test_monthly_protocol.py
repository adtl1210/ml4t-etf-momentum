from pathlib import Path
import numpy as np,pandas as pd,pytest
from etfmom.labels import compute_labels
from etfmom.dataset import monthly_dataset
from etfmom.cv import split_fold
from etfmom.backtest import MonthlyCashEngine,release_lag
from etfmom.models import Winsorizer
from etfmom.inference import psr,expected_max_sr,min_track_record
ROOT=Path(__file__).resolve().parents[1]
def test_monthly_label_boundaries_and_cash():
    dates=pd.bdate_range('2019-01-01','2019-06-28');frames=[]
    for s in ['SPY','QQQ','IEF','TLT','GLD']:
        g=pd.DataFrame(dict(date=dates,symbol=s,open=100.,dividend=0.,capital_gain=0.,cash_rate=0.))
        g.loc[g.date.eq('2019-02-01'),'dividend']=5.
        g.loc[g.date.eq('2019-02-15'),'dividend']=2.
        g.loc[g.date.eq('2019-03-01'),'dividend']=3.
        frames.append(g)
    panel=pd.concat(frames);m=compute_labels(panel);a=m.iloc[0]
    assert a.entry_date==pd.Timestamp('2019-02-01') and a.label_end==pd.Timestamp('2019-03-01')
    assert a.target==pytest.approx(.05)
    panel['cash_rate']=.01
    with pytest.raises(ValueError):compute_labels(panel)
def test_winsor_training_only():
    w=Winsorizer().fit(np.array([[0.],[1.],[2.],[3.]]));before=w.high_.copy()
    assert w.transform([[10000.]])[0,0]==before[0]
    np.testing.assert_equal(w.high_,before)
def test_real_folds():
    p=pd.read_parquet(ROOT/'data/processed/panel.parquet');_,m=monthly_dataset(p)
    assert m.label_end.max()<pd.Timestamp('2024-01-01')
    for y in range(2013,2024):
        b=split_fold(m,y)
        for a,c in [('inner_train','inner_validation'),('final_fit','calibration'),('calibration','outer')]:
            assert b[a].label_end.max()<b[c].date.min()
        assert b['inner_validation'].date.nunique()==24 and b['calibration'].date.nunique()==12
def test_daily_risk_and_cost():
    d=pd.bdate_range('2019-01-02',periods=20);price=np.array([100.]*7+[50.]*13)
    g=pd.DataFrame(dict(date=d,ticker='SPY',open=price,close=price,distribution=0.,adv20_shares=1e6))
    a=MonthlyCashEngine(g,d[0],d[-1]).run({d[1]:{'SPY':.5},d[12]:{'SPY':.5}})
    n=a['nav'];t=a['trades'];trigger=n.loc[n.risk_stage.eq(4),'date'].min()
    assert trigger==d[8] and t.loc[t.date.ge(trigger),'side'].eq('SELL').all()
    np.testing.assert_allclose(t.cost,t.notional*.0005)
    np.testing.assert_allclose(n.nav,n.cash+n.sale_receivables+n.distribution_receivables+n.position_value)
    assert release_lag('2024-05-28')==2
def test_inference_consistency():
    r=np.random.default_rng(42).normal(.001,.01,3000)
    assert psr(r,0)>psr(r,.1)
    assert expected_max_sr(.01,20)>expected_max_sr(.01,5)>0
    assert expected_max_sr(.01,1)==0 and min_track_record(r)>1
