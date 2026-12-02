"""Exploratory feature redundancy on prior 2013 inner-training dates only; not selection."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

BASE=Path(__file__).resolve().parents[2]/'outputs/m2_final_20261201/DIAGNOSTIC_NOT_FOR_BACKTEST'
df=pd.read_parquet(BASE/'features_monthly_diagnostic.parquet')
feature_names=json.loads((BASE/'diagnostic_receipt.json').read_text())['feature_names']
sample=df[(df.date>='2007-02-28') & (df.date<='2009-09-30')].copy()
if sample.date.max()>=pd.Timestamp('2024-01-01'):raise ValueError('Holdout guard')
if sample.empty:raise ValueError('No training rows')
complete=sample.dropna(subset=feature_names).copy()
if not np.isfinite(complete[feature_names].to_numpy()).all():raise ValueError('Nonfinite feature')
corr=complete[feature_names].corr(method='pearson')
pairs=[]
for i,c1 in enumerate(feature_names):
 for c2 in feature_names[i+1:]:
  value=corr.loc[c1,c2]
  if np.isfinite(value) and abs(value)>=.90:pairs.append({'feature_1':c1,'feature_2':c2,'correlation':float(value)})
pairs.sort(key=lambda x:-abs(x['correlation']))
out={'scope':'development-only diagnostic, not feature selection','dates':'2007-02-28 through 2009-09-30; prior 2013 inner-training dates, new final folds not frozen',
     'rows':len(complete),'months':complete.date.nunique(),'symbols':complete.symbol.nunique(),
     'method':'pooled Pearson; market-wide features repeated across 20 symbols; observations are dependent',
     'pairs_abs_ge_0_90':pairs,'limitations':['No causal, significance or predictive claim','No model or target used','Source and corporate-action checks unresolved',
        'All20 breadth is temporary; final eligibility not implemented','Correlation threshold is descriptive; no automated feature removal']}
(BASE/'feature_corr_training_only.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
