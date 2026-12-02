import unittest
import numpy as np
import pandas as pd
from build_diagnostic import compute, FEATURES

class DiagnosticFeaturesTest(unittest.TestCase):
    def panel(self):
        dates=pd.bdate_range('2010-01-01',periods=360)
        parts=[]
        for n,symbol in enumerate(['SPY','IWM']):
            r=.001*np.sin(np.arange(len(dates))*.08+n)+.0002
            r[0]=np.nan
            parts.append(pd.DataFrame({'date':dates,'symbol':symbol,'ret_cc':r}))
        return pd.concat(parts).sort_values(['date','symbol']).reset_index(drop=True)
    def test_future_perturbation_does_not_change_past(self):
        original=self.panel(); modified=original.copy();cut=pd.Timestamp('2011-02-01')
        modified.loc[modified.date>cut,'ret_cc'] *= 5
        a=compute(original);b=compute(modified)
        pd.testing.assert_frame_equal(a[a.date<=cut].reset_index(drop=True), b[b.date<=cut].reset_index(drop=True),check_exact=True)
        self.assertEqual(len(FEATURES),20)
    def test_missing_returns_rejected(self):
        panel=self.panel();panel.loc[10,'ret_cc']=np.nan
        with self.assertRaises(ValueError):compute(panel)

if __name__=='__main__':unittest.main()
