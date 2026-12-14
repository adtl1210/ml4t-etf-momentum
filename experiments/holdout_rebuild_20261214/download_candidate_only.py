"""Single recorded Yahoo 2026 download; never computes performance.

The reservation is local and does not prove an untouched sample. If the
attempt fails, preserve it and review before any new request.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,subprocess,sys,platform
import numpy as np
import pandas as pd
import exchange_calendars as xcals
ROOT=Path(__file__).resolve().parents[2]
START='2026-01-02'; END='2026-11-30'; EXCLUSIVE='2026-12-01'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*args):return subprocess.run(['git',*args],cwd=ROOT,check=True,capture_output=True,text=True).stdout.strip()
def preflight(r,model,protocol,prep):
    if r['period']!=[START,END] or len(r['symbols'])!=20 or len(set(r['symbols']))!=20:raise ValueError('period or universe mismatch')
    if r['classification']!='DATA_ACCESS_LOCK_WITH_DISCLOSED_EXPOSURE_NOT_PIT_CERTIFIED':raise ValueError('invalid classification')
    if sha(model)!=r['model_sha256'] or sha(protocol)!=r['protocol_sha256'] or sha(prep)!=r['preparation_receipt_sha256']:raise ValueError('frozen input mismatch')
    if git('rev-parse','HEAD')!=r['code_commit'] or git('rev-list','-n','1',r['code_tag'])!=r['code_commit']:raise ValueError('code/tag mismatch')
    if git('status','--porcelain','--untracked-files=no'):raise ValueError('tracked tree is dirty')
    if not r['prior_exposure_disclosed'] or r['independent_review_completed'] is not False:raise ValueError('missing exposure or review status')

def reserve(access,out,r):
    if access.exists() or out.exists():raise FileExistsError('previous reservation or output exists; review before any repeat')
    access.parent.mkdir(parents=True,exist_ok=True)
    receipt={'status':'RESERVED_BEFORE_VENDOR_ACCESS','started_utc':datetime.now(timezone.utc).isoformat(),'freeze_commit':r['code_commit'],'freeze_tag':r['code_tag'],'period':[START,END],
      'classification':r['classification'],'limits':['Three 2026 SPY dividend values previously displayed per ledger','User reports no 2026 price/return/strategy performance seen','Other exposure unknown','Yahoo vintage not PIT-certified','No independent reviewer'], 'records':[]}
    with access.open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
    out.mkdir(parents=True);return receipt

def inspect(frame):
    needed=['Open','High','Low','Close','Volume','Dividends','Stock Splits']
    if frame.empty or not set(needed).issubset(frame.columns):raise ValueError('empty or missing fields')
    idx=pd.DatetimeIndex(frame.index)
    if idx.tz is not None:idx=idx.tz_convert('America/New_York').tz_localize(None)
    idx=idx.normalize()
    cal=xcals.get_calendar('XNYS',start=START,end=END)
    exp=pd.DatetimeIndex(cal.sessions_in_range(START,END)).tz_localize(None)
    if idx.has_duplicates or not idx.equals(exp):raise ValueError('dates do not exactly match exchange sessions')
    vals=frame[needed].to_numpy(dtype=float)
    if not np.isfinite(vals).all():raise ValueError('nonfinite data')
    if (frame[['Open','High','Low','Close','Volume']]<=0).any().any() or (frame['Dividends']<0).any():raise ValueError('invalid data')
    if (frame.High<frame[['Open','Low','Close']].max(axis=1)).any() or (frame.Low>frame[['Open','High','Close']].min(axis=1)).any():raise ValueError('invalid OHLC')
    return {'rows':len(frame),'split_events':int(frame['Stock Splits'].ne(0).sum()),'dividend_events':int(frame.Dividends.ne(0).sum())}

def main():
    p=argparse.ArgumentParser()
    for name in ('freeze','model','protocol','preparation-receipt','access-record','output'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();r=json.loads(a.freeze.read_text())
    preflight(r,a.model,a.protocol,a.preparation_receipt)
    rec=reserve(a.access_record,a.output,r);rec['freeze_record_sha256']=sha(a.freeze)
    try:
        import yfinance as yf
        rec['environment']={'python':sys.version.split()[0],'platform':platform.platform(),'pandas':pd.__version__,'yfinance':yf.__version__}
        raw_dir=a.output/'vendor_raw';raw_dir.mkdir()
        for symbol in r['symbols']:
            item={'symbol':symbol,'status':'REQUESTING'};rec['records'].append(item)
            a.access_record.write_text(json.dumps(rec,indent=2)+'\n')
            try:
                f=yf.Ticker(symbol).history(start='2026-01-01',end=EXCLUSIVE,auto_adjust=False,actions=True,repair=False,timeout=25)
                f.to_csv(raw_dir/(symbol+'.csv'),index=True,float_format='%.17g')
                item['sha256']=sha(raw_dir/(symbol+'.csv'));item.update(inspect(f));item['status']='SUCCESS'
            except Exception as e:
                item['status']='FAILED';item['error_type']=type(e).__name__;item['error']=str(e)[:250]
                raise
            finally:a.access_record.write_text(json.dumps(rec,indent=2)+'\n')
        splits=sum(x['split_events'] for x in rec['records'])
        rec.update(status='COMPLETE' if splits==0 else 'DOWNLOADED_SPLITS_REQUIRE_REVIEW_DO_NOT_RUN',success_count=len(rec['records']),total_split_events=splits,finished_utc=datetime.now(timezone.utc).isoformat())
    except Exception as e:
        rec.update(status='FAILED_DO_NOT_REPEAT_WITHOUT_REVIEW',error_type=type(e).__name__,error=str(e)[:250],finished_utc=datetime.now(timezone.utc).isoformat())
        a.access_record.write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps({'status':rec['status'],'completed_symbols':sum(x.get('status')=='SUCCESS' for x in rec['records']),'error_type':rec['error_type'],'error':rec['error']}));return 1
    a.access_record.write_text(json.dumps(rec,indent=2)+'\n')
    (a.output/'download_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
    print(json.dumps({'status':rec['status'],'success_count':rec['success_count'],'total_split_events':rec['total_split_events']}));return 0
if __name__=='__main__':raise SystemExit(main())
