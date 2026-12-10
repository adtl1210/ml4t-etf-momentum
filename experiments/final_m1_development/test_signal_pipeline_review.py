"""The entire panel is invented; no vendor or real holdout data is read."""
import unittest
import numpy as np
import pandas as pd
import exchange_calendars as xcals
from signal_pipeline_review import prepare
from evaluation_account_review import simulate


def fixture():
 cal=xcals.get_calendar('XNYS',start='2006-01-01',end='2025-12-31')
 dates=pd.DatetimeIndex(cal.sessions_in_range('2006-01-03','2025-12-31')).tz_localize(None)
 symbols=['SPY','IWM']+[f'Z{i:02}' for i in range(18)]
 t=np.arange(len(dates),dtype=float);frames=[]
 for i,s in enumerate(symbols):
  price=80*np.exp(.0002*t+.015*np.sin(t/(31+i))+.004*np.cos(t/(7+i)))
  frames.append(pd.DataFrame({'date':dates,'symbol':s,'open':price*(1+.001*np.sin(t/3)),
      'close':price,'volume':1_000_000.+i*1000.,'dividend':0.,'capital_gain':0.,'split':0.,'cash_rate':0.}))
 return pd.concat(frames,ignore_index=True),symbols


class PipelineTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.panel,cls.symbols=fixture()
  cls.out=prepare(cls.panel,symbols=cls.symbols)

 def test_pipeline_reaches_all_three_accounts(self):
  out=self.out
  strategy=simulate(out['daily'],out['decisions'],out['market'])
  self.assertEqual(strategy['nav'].date.iloc[-1],pd.Timestamp('2025-12-31'))
  spy={d:{'SPY':1.} for d in out['decisions']}
  equal={d:{s:.05 for s in self.symbols} for d in out['decisions']}
  for kind,signals in [('SPY_buyhold',spy),('EqualWeight20_monthly',equal)]:
   result=simulate(out['daily'],signals,out['market'],benchmark=kind)
   self.assertEqual(len(result['nav']),len(strategy['nav']))
   self.assertFalse(result['trades'].empty)
  self.assertLess(pd.Timestamp(out['fits'][2024]['last_label_end']),pd.Timestamp('2023-12-29'))
  self.assertLess(pd.Timestamp(out['fits'][2025]['last_label_end']),pd.Timestamp('2024-12-31'))

 def test_future_changes_cannot_change_2024_fit_or_earlier_signals(self):
  changed=self.panel.copy()
  mask=changed.date.ge('2024-11-01')
  changed.loc[mask,'open']*=1.5
  changed.loc[mask,'close']*=1.5
  other=prepare(changed,symbols=self.symbols)
  self.assertEqual(self.out['fits'][2024],other['fits'][2024])
  self.assertNotEqual(self.out['fits'][2025]['training_values_sha256'],other['fits'][2025]['training_values_sha256'])
  for day in self.out['decisions']:
   if day<pd.Timestamp('2024-11-01'):
    self.assertEqual(self.out['decisions'][day],other['decisions'][day])

 def test_unreviewed_split_refused(self):
  data=self.panel.copy();data.loc[0,'split']=2.
  with self.assertRaisesRegex(ValueError,'split basis'):prepare(data,symbols=self.symbols)


if __name__=='__main__':unittest.main()
