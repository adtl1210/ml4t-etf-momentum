"""DRAFT 2026 single-use runner. Do not execute on market data until review.

Preliminary local safeguards do not establish an independent or pristine holdout.
A local access file cannot prevent another checkout, a human, or a vendor from
reading data; preserve all access logs and disclose all exposures.
"""
from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import argparse, hashlib, json, subprocess, sys
import numpy as np
import pandas as pd
import exchange_calendars as xcals
import lightgbm as lgb
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/final_m1_development'))
from evaluation_data_review import load_verified_panel
from evaluation_account_review import simulate
from evaluation_metrics_review import summarize
from signal_candidate import prepare, END
from diagnostics_candidate import labels_and_ic, sharpe_ci

START=pd.Timestamp('2026-01-02')
CONFIRM='I authorize one recorded evaluation of the documented 2026 candidate'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def verify_freeze(record, *, model_path, protocol_path, git):
    required=('freeze_commit','freeze_tag','protocol_sha256','model_sha256','q80','universe','acknowledgements','preparation_receipt_sha256','manifest_sha256','dev_panel_sha256','old_receipt_sha256','split_amendment_sha256')
    if any(not record.get(x) for x in required):raise ValueError('incomplete freeze record')
    if record['acknowledgements'] != ['2026_SPY_dividend_exposure','retrospective_universe','PIT_not_certified','DSR_trial_count_incomplete','single_operator']:
        raise ValueError('missing recorded limitations')
    if record.get('independent_review_completed') is not False: raise ValueError('independent review must not be invented')
    if len(record['universe'])!=20 or len(set(record['universe']))!=20:raise ValueError('invalid universe')
    if sha(model_path)!=record['model_sha256'] or sha(protocol_path)!=record['protocol_sha256']:raise ValueError('frozen file hash mismatch')
    if git('rev-parse','HEAD')!=record['freeze_commit'] or git('rev-list','-n','1',record['freeze_tag'])!=record['freeze_commit']:
        raise ValueError('wrong frozen commit or tag')
    if git('status','--porcelain','--untracked-files=no'):raise ValueError('tracked working tree dirty')
    if not np.isfinite(float(record['q80'])) or float(record['q80'])<=0:raise ValueError('invalid volatility threshold')

def reserve(path, output, record):
    path=Path(path);output=Path(output)
    if path.exists() or output.exists():raise FileExistsError('previous reservation or output exists; do not repeat')
    path.parent.mkdir(parents=True,exist_ok=True)
    info={'status':'RESERVED_BEFORE_FETCH','created_utc':datetime.now(timezone.utc).isoformat(),
          'freeze_commit':record['freeze_commit'],'freeze_tag':record['freeze_tag'],
          'period_start':str(START.date()),'period_end':str(END.date()),
          '2026_data_reviewed_prior_to_this_run':'three SPY dividend values previously printed; further exposure unknown',
          'limitations':record['acknowledgements']}
    with path.open('x') as f:json.dump(info,f,indent=2);f.write('\n')
    output.mkdir(parents=True)
    return info

def standardize(frame,symbol):
    required=['Open','High','Low','Close','Volume','Dividends','Stock Splits']
    if frame.empty or not set(required).issubset(frame.columns):raise ValueError(symbol+': missing data')
    idx=pd.DatetimeIndex(frame.index)
    if idx.tz is not None:idx=idx.tz_convert('America/New_York').tz_localize(None)
    idx=idx.normalize();frame=frame.copy();frame.index=idx
    cal=xcals.get_calendar('XNYS',start=str(START.date()),end=str(END.date()))
    wanted=pd.DatetimeIndex(cal.sessions_in_range(START,END)).tz_localize(None)
    if idx.has_duplicates or not idx.equals(wanted):raise ValueError(symbol+': session gap, duplicate or unexpected date')
    values=frame[required].to_numpy(dtype=float)
    if not np.isfinite(values).all():raise ValueError(symbol+': missing values')
    if (frame[['Open','High','Low','Close','Volume']]<=0).any().any() or (frame['Dividends']<0).any():raise ValueError(symbol+': invalid values')
    if (frame['High']<frame[['Open','Low','Close']].max(axis=1)).any() or (frame['Low']>frame[['Open','High','Close']].min(axis=1)).any():raise ValueError(symbol+': inconsistent OHLC')
    if frame['Stock Splits'].ne(0).any():raise ValueError(symbol+': split event is unsupported; stop without revising protocol on this sample')
    out=frame[required].rename(columns={'Open':'open','High':'high','Low':'low','Close':'close','Volume':'volume','Dividends':'dividend','Stock Splits':'split'}).copy()
    out['capital_gain']=frame['Capital Gains'] if 'Capital Gains' in frame else 0.
    if not np.isfinite(out.capital_gain).all() or (out.capital_gain<0).any():raise ValueError(symbol+': invalid capital gains')
    out['cash_rate']=0.;out['symbol']=symbol;out.index.name='date'
    return out.reset_index()

def evaluate(history, new_frames, *, symbols, model, q80):
    data=pd.concat([history,*new_frames],ignore_index=True).sort_values(['date','symbol'],kind='stable')
    ins=prepare(data,symbols=symbols,model=model,q80=q80)
    bars,market=ins['daily'],ins['market'];ml,rule=ins['model_decisions'],ins['rule_decisions']
    accounts={'LightGBM_C':simulate(bars,ml,market,candidate='C'),
              'Rule_C':simulate(bars,rule,market,candidate='C'),
              'SPY':simulate(bars,{d:{'SPY':1.} for d in ml},market,benchmark='SPY_buyhold'),
              'EqualWeight20':simulate(bars,{d:{s:.05 for s in symbols} for d in ml},market,benchmark='EqualWeight20_monthly')}
    dates=None;metrics={}
    for name,result in accounts.items():
        current=result['nav'].date.tolist()
        if dates is None:dates=current
        elif dates!=current:raise ValueError('account calendars differ')
        metrics[name]=summarize(result['nav'],result['trades'])
        metrics[name]['sharpe_95_bootstrap']=sharpe_ci(result['nav'])
    labels,ic=labels_and_ic(bars,ins['scores'])
    return accounts,metrics,ins['scores'],labels,ic

def main():
    p=argparse.ArgumentParser()
    for name in ('freeze','protocol','model','dev-panel','manifest','old-receipt','old-vendor-dir','split-amendment','preparation-receipt','download-receipt','vendor-dir','access-record','output'):
        p.add_argument('--'+name,required=True,type=Path)
    p.add_argument('--confirm',required=True);a=p.parse_args()
    if a.confirm!=CONFIRM:raise ValueError('missing explicit one-shot invocation')
    record=json.loads(a.freeze.read_text())
    git=lambda *args:subprocess.run(['git',*args],cwd=ROOT,check=True,capture_output=True,text=True).stdout.strip()
    verify_freeze(record,model_path=a.model,protocol_path=a.protocol,git=git)
    if sha(a.preparation_receipt)!=record['preparation_receipt_sha256']:
        raise ValueError('preparation receipt hash mismatch')
    prep=json.loads(a.preparation_receipt.read_text())
    if prep['model_sha256']!=record['model_sha256'] or float(prep['train_q80'])!=float(record['q80']) or prep['training_cutoff']!='2025-12-31':
        raise ValueError('model or training threshold differs from preparation receipt')
    if sha(a.manifest)!=record['manifest_sha256'] or sha(a.dev_panel)!=record['dev_panel_sha256'] or sha(a.old_receipt)!=record['old_receipt_sha256'] or sha(a.split_amendment)!=record['split_amendment_sha256']:
        raise ValueError('prior dataset hash mismatch')
    receipt=reserve(a.access_record,a.output,record)
    try:
        manifest=json.loads(a.manifest.read_text());amend=json.loads(a.split_amendment.read_text())
        if set(manifest['universe'])!=set(record['universe']):raise ValueError('universe mismatch')
        history=load_verified_panel(dev_panel=a.dev_panel,selection_manifest=a.manifest,access_receipt=a.old_receipt,holdout_dir=a.old_vendor_dir,split_amendment=amend)
        history=history[['date','symbol','open','high','low','close','volume','dividend','capital_gain','split','cash_rate']]
        # Read exactly the once-downloaded, hash-bound files; no second fetch.
        download=json.loads(a.download_receipt.read_text())
        if download.get('status')!='COMPLETE' or download.get('freeze_commit')!=record['freeze_commit'] or download.get('total_split_events')!=0:
            raise ValueError('download receipt incomplete, mismatched, or unsupported splits')
        items=download.get('records',[])
        if len(items)!=20 or {x.get('symbol') for x in items}!=set(record['universe']):raise ValueError('incomplete download universe')
        frames=[];hashes={}
        for item in items:
            symbol=item['symbol'];path=a.vendor_dir/(symbol+'.csv')
            if item.get('status')!='SUCCESS' or not path.is_file() or sha(path)!=item.get('sha256'):
                raise ValueError('downloaded file hash or status mismatch: '+symbol)
            raw=pd.read_csv(path,index_col=0)
            raw.index=pd.to_datetime(raw.index,utc=True,errors='raise').tz_convert('America/New_York')
            hashes[symbol]=sha(path);frames.append(standardize(raw,symbol))
        receipt['download_receipt_sha256']=sha(a.download_receipt)
        model=lgb.Booster(model_file=str(a.model))
        accounts,metrics,scores,labels,ic=evaluate(history,frames,symbols=record['universe'],model=model,q80=float(record['q80']))
        out=a.output/'results';out.mkdir()
        for name,result in accounts.items():
            result['nav'].to_csv(out/(name+'_nav.csv'),index=False,float_format='%.17g')
            result['trades'].to_csv(out/(name+'_trades.csv'),index=False,float_format='%.17g')
            (out/(name+'_events.json')).write_text(json.dumps(result['events'],default=str,indent=2)+'\n')
        scores.to_csv(out/'monthly_scores.csv',index=False,float_format='%.17g')
        labels.to_csv(out/'completed_monthly_labels.csv',index=False,float_format='%.17g')
        receipt.update(signal_ic=ic,sharpe_ci_method='circular block bootstrap, 21 sessions, 4000 iterations, seed 17; conditional on selected sample')
        receipt.update(status='COMPLETE',completed_utc=datetime.now(timezone.utc).isoformat(),raw_sha256=hashes,metrics=metrics,
                       output_sha256={x.name:sha(x) for x in out.iterdir()},classification='RETROSPECTIVE_NEW_PERIOD_WITH_DISCLOSED_PRIOR_EXPOSURE')
    except Exception as exc:
        receipt.update(status='FAILED_DO_NOT_REPEAT_WITHOUT_REVIEW',error_type=type(exc).__name__,error=str(exc)[:300])
        a.access_record.write_text(json.dumps(receipt,indent=2)+'\n');raise
    a.access_record.write_text(json.dumps(receipt,indent=2)+'\n')
    (a.output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'metrics':metrics},indent=2))
if __name__=='__main__':main()
