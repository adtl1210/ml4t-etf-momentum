import unittest
from math import sin
import pandas as pd
from calibrate_synthetic import calibrate

class CalibrationIntegrationTests(unittest.TestCase):
 def fixture(self):
    days=pd.bdate_range('2018-01-01','2019-12-31'); names=['SPY','A','B','C','D']
    rows=[]
    for i,d in enumerate(days):
        for j,s in enumerate(names):
            p=100.+.03*i+2.*sin(i/17.+j)
            rows.append({'date':d,'ticker':s,'open':p,'close':p,'distribution':0.,'adv20_shares':1e6})
    market={d:{'vol':.15,'q80':999.,'above_ma200':True,'mom63_positive':True} for d in days}
    ends=pd.Series(days,index=days).groupby(days.to_period('M')).max()
    dec={d:{s:.2 for s in names} for d in ends}
    observations=tuple((str(d.date()),.1+.005*i) for i,d in enumerate(pd.date_range('2016-01-31',periods=24,freq='ME')))
    months=tuple(str(x) for x in pd.period_range('2018-01','2019-12',freq='M'))
    return pd.DataFrame(rows),dec,market,observations,months
 def test_training_only_threshold_and_24_month_candidates(self):
    daily,dec,market,obs,months=self.fixture()
    result=calibrate(daily,dec,market,training_observations=obs,training_end='2017-12-31',validation_months=months,synthetic=True)
    self.assertEqual(set(result['candidates']),{'A','B','C'})
    self.assertEqual([x['return_count'] for x in result['candidates'].values()],[24,24,24])
    self.assertAlmostEqual(result['q80'],.192)
    self.assertIn(result['selected'],{'A','B','C'})
 def test_training_overlap_fails_closed(self):
    daily,dec,market,obs,months=self.fixture()
    with self.assertRaises(ValueError):calibrate(daily,dec,market,training_observations=obs,training_end='2018-01-01',validation_months=months,synthetic=True)
    with self.assertRaises(ValueError):calibrate(daily,dec,market,training_observations=obs,training_end='2017-12-31',validation_months=months)
