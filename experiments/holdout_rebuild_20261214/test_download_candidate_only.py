import tempfile,unittest
from pathlib import Path
from download_candidate_only import reserve,inspect
import pandas as pd
import exchange_calendars as xcals
class DownloadGateTests(unittest.TestCase):
 def test_reservation_cannot_overwrite(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);r={'code_commit':'a','code_tag':'b','classification':'fixture'}
   reserve(p/'access.json',p/'out',r)
   with self.assertRaises(FileExistsError):reserve(p/'access.json',p/'out',r)
 def test_missing_session_fails(self):
  days=pd.DatetimeIndex(xcals.get_calendar('XNYS',start='2026-01-02',end='2026-11-30').sessions_in_range('2026-01-02','2026-11-30')).tz_localize(None)
  f=pd.DataFrame({'Open':1.,'High':1.1,'Low':.9,'Close':1.,'Volume':100.,'Dividends':0.,'Stock Splits':0.},index=days)
  self.assertEqual(inspect(f)['rows'],len(days))
  with self.assertRaisesRegex(ValueError,'sessions'):inspect(f.iloc[1:])
if __name__=='__main__':unittest.main()
