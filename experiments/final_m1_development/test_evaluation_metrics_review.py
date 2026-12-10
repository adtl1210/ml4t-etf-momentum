import unittest
import numpy as np
import pandas as pd
from evaluation_metrics_review import summarize

class MetricsTests(unittest.TestCase):
 def test_known_drawdown_return_and_turnover(self):
  nav=pd.DataFrame({'date':pd.to_datetime(['2023-12-29','2024-01-02','2024-01-03']),
                    'nav':[100.,120.,90.],'gross':[0.,.5,.5],'cost':[0.,1.,0.]})
  trades=pd.DataFrame({'notional':[20.,30.]})
  result=summarize(nav,trades)
  self.assertAlmostEqual(result['total_return'],-.1)
  self.assertAlmostEqual(result['max_drawdown'],.25)
  self.assertAlmostEqual(result['turnover_notional_over_mean_daily_nav'],50/(310/3))
  self.assertEqual(result['return_sessions'],2)
 def test_bad_or_constant_values(self):
  nav=pd.DataFrame({'date':pd.date_range('2023-01-01',periods=3),'nav':[100.]*3,'gross':[0.]*3,'cost':[0.]*3})
  self.assertIsNone(summarize(nav,pd.DataFrame())['sharpe_daily_annualized_cash0'])
  nav.loc[1,'nav']=np.nan
  with self.assertRaisesRegex(ValueError,'invalid NAV'):summarize(nav,pd.DataFrame())

if __name__=='__main__':unittest.main()
