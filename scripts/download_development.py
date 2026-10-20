from pathlib import Path
import json,hashlib,time
import numpy as np
import yfinance as yf
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'results/data_quality';out.mkdir(parents=True,exist_ok=True)
raw=ROOT/'data/raw/development';raw.mkdir(parents=True,exist_ok=True)
yf.set_tz_cache_location(str(ROOT/'.cache/yfinance'))
records=[]
for symbol in ['SPY','QQQ','IEF','TLT','GLD']:
 record={'symbol':symbol,'start_requested':'2006-01-01','end_exclusive':'2024-01-01','yfinance_version':yf.__version__,'auto_adjust':False,'repair':False,'holdout_evaluations':0}
 try:
  df=yf.Ticker(symbol).history(start='2006-01-01',end='2024-01-01',auto_adjust=False,actions=True,repair=False,timeout=20)
  if df.empty:raise ValueError('Empty provider response')
  if str(df.index.max().date())>='2024-01-01':raise ValueError('Provider returned dates outside development request')
  p=raw/f'{symbol}_2006_2023.csv';df.to_csv(p)
  v=df[['Open','High','Low','Close','Volume']]
  bad=(~np.isfinite(v.to_numpy()).all(axis=1)) | (~v[['Open','High','Low','Close']].gt(0).all(axis=1).to_numpy()) | v.Volume.lt(0).to_numpy() | v.High.lt(v[['Open','Low','Close']].max(axis=1)).to_numpy() | v.Low.gt(v[['Open','High','Close']].min(axis=1)).to_numpy()
  record.update(status='SUCCESS',rows=len(df),columns=list(df.columns),start=str(df.index.min()),end=str(df.index.max()),invalid_ohlcv_rows=int(bad.sum()),duplicate_dates=int(df.index.duplicated().sum()),zero_volume_rows=int(df.Volume.eq(0).sum()),dividend_event_rows=int(df.Dividends.ne(0).sum()),split_event_rows=int(df['Stock Splits'].ne(0).sum()),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
 except Exception as e:record.update(status='ERROR',error_type=type(e).__name__,error=str(e))
 records.append(record);print(symbol,record['status'],record.get('rows'),flush=True)
 (out/'five_development_access.json').write_text(json.dumps({'classification':'Development data access and row checks only; not raw/PIT certification','holdout_evaluations':0,'records':records},indent=2)+'\n')
 time.sleep(1)
