"""Prepare a fixed 2026 candidate using 2006–2025 only; never load 2026 data.

This is exploratory preparation, not a frozen protocol, holdout runner, or PIT certification.
"""
from pathlib import Path
import sys, json, hashlib, argparse, platform
import numpy as np
import pandas as pd
import exchange_calendars as xcals
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/final_m1_development'))
sys.path.insert(0,str(ROOT/'experiments/final_20261202'))
from evaluation_data_review import load_verified_panel, sha
from build_diagnostic import compute, FEATURES
from fit_development_models_v2 import make_model
from annual_refit_contract import training_q80

CUTOFF=pd.Timestamp('2025-12-31')

def build_training(panel, symbols):
    data=panel.copy()
    data['date']=pd.to_datetime(data.date,errors='raise')
    if data.date.isna().any() or data.date.max()!=CUTOFF or data.date.min()>pd.Timestamp('2006-01-03'):
        raise ValueError('training input must end on 2025-12-31; future input forbidden')
    if data.duplicated(['date','symbol']).any() or set(data.symbol)!=set(symbols) or not data.cash_rate.eq(0).all():
        raise ValueError('invalid key, universe or cash')
    if data['split'].ne(0).any(): raise ValueError('unreviewed split basis')
    if not data.groupby('date').symbol.nunique().eq(20).all(): raise ValueError('incomplete cross-section')
    days=pd.DatetimeIndex(sorted(data.date.unique()))
    calendar=xcals.get_calendar('XNYS',start=str(days[0].date()),end=str(CUTOFF.date()))
    sessions=pd.DatetimeIndex(calendar.sessions_in_range(days[0],CUTOFF)).tz_localize(None)
    if not days.equals(sessions): raise ValueError('missing exchange sessions')
    data=data.sort_values(['symbol','date'],kind='stable').reset_index(drop=True)
    data['ret_cc']=data.groupby('symbol',sort=False).apply(lambda g:(g.close+g.dividend+g.capital_gain)/g.close.shift(1)-1,include_groups=False).reset_index(level=0,drop=True).sort_index()
    if not np.isfinite(data[['open','close','volume','dividend','capital_gain']].to_numpy(dtype=float)).all(): raise ValueError('invalid inputs')
    feats=compute(data)
    ends=pd.Series(days,index=days).groupby(days.to_period('M')).max().tolist()
    indexed={symbol:grp.set_index('date').sort_index() for symbol,grp in data.groupby('symbol')}
    labels=[]
    for left,right in zip(ends[:-1],ends[1:]):
        ei,xi=days.get_loc(left)+1,days.get_loc(right)+1
        if xi>=len(days) or days[xi]>=CUTOFF: continue
        entry,exit_=days[ei],days[xi]
        for symbol in sorted(symbols):
            g=indexed[symbol];dist=g.dividend+g.capital_gain
            target=(g.loc[exit_,'open']+dist.loc[(dist.index>entry)&(dist.index<=exit_)].sum())/g.loc[entry,'open']-1
            labels.append({'date':left,'symbol':symbol,'entry_date':entry,'label_end':exit_,'target':float(target)})
    labels=pd.DataFrame(labels).sort_values(['date','symbol'],kind='stable').reset_index(drop=True)
    if labels.empty or not (labels.label_end<CUTOFF).all():raise ValueError('unavailable label')
    train=labels.merge(feats,on=['date','symbol'],validate='one_to_one',how='left',indicator=True)
    if not train['_merge'].eq('both').all() or np.isinf(train[FEATURES].to_numpy(dtype=float)).any():raise ValueError('invalid features')
    spy=data[data.symbol.eq('SPY')].set_index('date').sort_index()
    vol=spy.ret_cc.rolling(21,min_periods=21).std(ddof=1)*np.sqrt(252)
    monthly_vol=vol[vol.index.isin(ends)].rename('volatility').reset_index()
    q80=training_q80(monthly_vol,train,CUTOFF)
    return train.drop(columns='_merge'),q80

def main():
    p=argparse.ArgumentParser()
    for name in ['dev-panel','manifest','download-receipt','old-vendor-dir','split-amendment','output']:
        p.add_argument('--'+name,required=True,type=Path)
    a=p.parse_args()
    if a.output.exists(): raise FileExistsError('never overwrite a prepared candidate')
    manifest=json.loads(a.manifest.read_text());amend=json.loads(a.split_amendment.read_text())
    panel=load_verified_panel(dev_panel=a.dev_panel,selection_manifest=a.manifest,access_receipt=a.download_receipt,holdout_dir=a.old_vendor_dir,split_amendment=amend)
    training,q80=build_training(panel,manifest['universe'])
    if not np.isfinite(training.target.to_numpy(dtype=float)).all():raise ValueError('invalid targets')
    model=make_model('LightGBM',20);model.fit(training[FEATURES],training.target)
    a.output.mkdir(parents=True)
    model_path=a.output/'candidate_2026_lightgbm.txt'; model_path.write_text(model.booster_.model_to_string())
    receipt={'classification':'DRAFT_PREPARATION_ONLY_NOT_FROZEN_NOT_PIT_CERTIFIED','created_utc':pd.Timestamp.now(tz='UTC').isoformat(),
      'training_cutoff':'2025-12-31','candidate_holdout_data_accessed':False,'no_2026_input_accepted':True,
      'row_count':len(training),'decision_months':training.date.nunique(),'last_training_decision':str(training.date.max().date()),'last_label_end':str(training.label_end.max().date()),
      'train_q80':q80,'model_sha256':sha(model_path),'code_sha256':sha(Path(__file__)),'feature_order':FEATURES,
      'prior_input_hashes':{'panel':sha(a.dev_panel),'manifest':sha(a.manifest),'vendor_receipt':sha(a.download_receipt),'split_amendment':sha(a.split_amendment)},
      'model_selection':'previously chosen LightGBM fixed parameters; preparation after observed 2024-2025 results; no 2026 performance used by this script',
      'limits':['Yahoo snapshot retrospectively adjusted, share/volume/action basis not fully verified','20 ETF universe retrospectively selected','2026 SPY dividend values previously displayed per research ledger','This output is a candidate, not a signed freeze or authorized holdout','Actual trial-count DSR and independent reviewer remain unresolved'],
      'environment':{'python':sys.version.split()[0],'platform':platform.platform(),'pandas':pd.__version__}}
    (a.output/'preparation_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
