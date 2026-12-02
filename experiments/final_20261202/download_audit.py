"""Download and audit ONLY 2006-2023 candidate daily data; research, not PIT certification."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys, time, platform
import numpy as np
import pandas as pd
import yfinance as yf
import exchange_calendars as xcals

SYMBOLS = ['SPY','QQQ','IWM','IWD','IWF','RSP','MDY','IJR','IJH','IJK','IYR','XLE','XLF','XLK','XLV','XLI','XLP','XLU','XLY','XLB']
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'outputs/m2_final_20261201'
RAW = OUT/'raw_development'
LOG = OUT/'access_audit.json'
CUTOFF = pd.Timestamp('2024-01-01')

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if RAW.exists() or LOG.exists():
        raise SystemExit('Output exists; preserve prior snapshot and choose new output before retrying.')
    RAW.mkdir()
    yf.set_tz_cache_location(str(OUT/'cache'))
    calendar=xcals.get_calendar('XNYS', start='2005-01-01', end='2024-01-01')
    sessions=pd.DatetimeIndex(calendar.sessions_in_range('2006-01-03','2023-12-29')).tz_localize(None)
    receipt={'status':'IN_PROGRESS','created_utc':now(),'classification':'development only; vendor history, NOT PIT certification',
             'requested_start':'2006-01-01','requested_end_exclusive':'2024-01-01','holdout_evaluations':0,
             'excludes_adjusted_close':'Adj Close is removed from saved output and model candidates; vendor response may embed later revisions.',
             'environment':{'python':sys.version,'platform':platform.platform(),'pandas':pd.__version__,'numpy':np.__version__,'yfinance':yf.__version__,'exchange_calendars':xcals.__version__},'records':[]}
    def save(): LOG.write_text(json.dumps(receipt, indent=2)+'\n')
    save()
    for symbol in SYMBOLS:
        rec={'symbol':symbol,'retrieval_started_utc':now(),'status':'ERROR'}
        try:
            frame=yf.Ticker(symbol).history(start='2006-01-01',end='2024-01-01',auto_adjust=False,actions=True,repair=False,timeout=25)
            if frame.empty: raise ValueError('Empty response')
            idx=pd.DatetimeIndex(frame.index)
            if idx.tz is not None: idx=idx.tz_convert('America/New_York').tz_localize(None)
            idx=idx.normalize()
            if idx.max()>=CUTOFF or idx.min()<pd.Timestamp('2006-01-01'): raise ValueError('Date outside requested development period')
            if idx.duplicated().any(): raise ValueError('Duplicate dates')
            required=['Open','High','Low','Close','Volume','Dividends','Stock Splits']
            missing=[c for c in required if c not in frame]
            if missing: raise ValueError('Missing columns: '+','.join(missing))
            frame=frame.drop(columns=['Adj Close'],errors='ignore').copy();frame.index=idx;frame.index.name='date';frame=frame.sort_index()
            o=frame[['Open','High','Low','Close','Volume']].apply(pd.to_numeric,errors='coerce')
            bad=(~np.isfinite(o.to_numpy()).all(axis=1))|(~o[['Open','High','Low','Close']].gt(0).all(axis=1).to_numpy())|o.Volume.lt(0).to_numpy()|o.High.lt(o[['Open','Low','Close']].max(axis=1)).to_numpy()|o.Low.gt(o[['Open','High','Close']].min(axis=1)).to_numpy()
            splits=frame.loc[frame['Stock Splits'].fillna(0).ne(0),'Stock Splits']
            path=RAW/f'{symbol}_2006_2023.csv'; frame.to_csv(path,lineterminator='\n')
            rec.update(status='SUCCESS',rows=len(frame),first_date=str(frame.index.min().date()),last_date=str(frame.index.max().date()),
                       missing_nyse_sessions=len(sessions.difference(frame.index)),extra_non_nyse=len(frame.index.difference(sessions)),
                       bad_ohlcv_rows=int(bad.sum()),zero_volume_rows=int(o.Volume.eq(0).sum()),dividend_events=int(frame['Dividends'].fillna(0).ne(0).sum()),
                       split_events=[{'date':str(d.date()),'factor':float(v)} for d,v in splits.items()],columns=list(frame.columns),sha256=sha(path),
                       acceptance='PENDING_CORPORATE_ACTIONS_AND_TEAM_REVIEW')
        except Exception as e:
            rec.update(error_type=type(e).__name__,error=str(e)[:300])
        rec['completed_utc']=now();receipt['records'].append(rec);save()
        print(symbol, rec['status'],rec.get('rows',''), 'missing',rec.get('missing_nyse_sessions','?'),'splits',len(rec.get('split_events',[])),flush=True)
        time.sleep(.4)
    receipt['status']='COMPLETE';receipt['success_count']=sum(r['status']=='SUCCESS' for r in receipt['records']);save()
    print('SUCCESS',receipt['success_count'],'/',len(SYMBOLS),flush=True)
    return 0 if receipt['success_count']==len(SYMBOLS) else 1
if __name__=='__main__':sys.exit(main())
