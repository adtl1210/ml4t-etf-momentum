"""Build conservative pay-date table from archived issuer/Nasdaq reconciliation only."""
from pathlib import Path
import hashlib,json
from datetime import datetime,timezone
import pandas as pd

ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'outputs/m2_final_20261201/FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN'
SOURCE=ROOT/'results/data_quality/distributions/reconciliation.csv'
OUT=BASE/'verified_pay_dates.csv';MAN=BASE/'verified_pay_dates_receipt.json'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 if OUT.exists() or MAN.exists():raise SystemExit('Already exists')
 source=pd.read_csv(SOURCE,parse_dates=['ex_date','record_date','payable_date'])
 if source[['symbol','ex_date']].duplicated().any():raise ValueError('Duplicate source events')
 panel=pd.read_parquet(BASE/'panel_corrected.parquet',columns=['date','symbol','dividend','capital_gain'])
 result=[];excluded=[]
 for r in source.itertuples(index=False):
  reason=None
  if r.symbol not in ('SPY','QQQ'):reason='out_of_scope'
  elif r.status not in ('match','source_only'):reason='unmatched_vendor_source'
  elif r.status=='source_only' and not (r.symbol=='QQQ' and r.ex_date==pd.Timestamp('2020-09-21')):reason='unapproved_source_only'
  elif pd.isna(r.ex_date) or pd.isna(r.payable_date) or pd.isna(r.record_date):reason='date_missing'
  elif r.ex_date>=pd.Timestamp('2024-01-01') or r.payable_date>=pd.Timestamp('2024-01-01'):reason='outside_development_payment_scope'
  elif r.record_date<r.ex_date or r.payable_date<r.record_date:reason='invalid_date_order'
  else:
   row=panel[(panel.symbol==r.symbol)&(panel.date==r.ex_date)]
   if len(row)!=1:reason='missing_ex_date_session'
   elif pd.isna(r.source_amount) or abs(float(row.iloc[0].dividend+row.iloc[0].capital_gain)-float(r.source_amount))>.001:reason='amount_mismatch'
  if reason:excluded.append({'symbol':r.symbol,'ex_date':str(r.ex_date.date()) if pd.notna(r.ex_date) else None,'reason':reason});continue
  result.append({'symbol':r.symbol,'ex_date':r.ex_date.strftime('%Y-%m-%d'),'payable_date':r.payable_date.strftime('%Y-%m-%d'),
     'vendor_amount':float(row.iloc[0].dividend+row.iloc[0].capital_gain),'source_amount':float(r.source_amount),'source':r.source,'source_status':r.status})
 df=pd.DataFrame(result).sort_values(['symbol','ex_date']).reset_index(drop=True)
 if df.duplicated(['symbol','ex_date']).any():raise ValueError('duplicate pay-date')
 df.to_csv(OUT,index=False,lineterminator='\n')
 all_events=panel[(panel.dividend+panel.capital_gain)>0].copy();all_events['ex_date']=all_events.date.dt.strftime('%Y-%m-%d')
 keyed=all_events.merge(df[['symbol','ex_date']],on=['symbol','ex_date'],how='left',indicator=True)
 info={'created_utc':datetime.now(timezone.utc).isoformat(),'status':'RECONCILED_PARTIAL_NOT_PIT_CERTIFIED','source_sha256':sha(SOURCE),'corrected_panel_sha256':sha(BASE/'panel_corrected.parquet'),'pay_dates_sha256':sha(OUT),
       'included_events':len(df),'included_by_symbol':df.groupby('symbol').size().to_dict(),
       'all_vendor_positive_events':len(all_events),'not_covered_events':int(keyed['_merge'].eq('left_only').sum()),
       'not_covered_by_symbol':keyed[keyed['_merge'].eq('left_only')].groupby('symbol').size().to_dict(),
       'excluded_review':excluded,'assumptions':['source historical reconciliation only, not pay-date knowledge timestamp certification','amount agreement tolerance <=0.001 USD/share','release first modeled session on/after valid pay date','unknown or unvalidated pay dates retained as restricted receivables','events with payment after 2023 kept restricted at development end','other 18 symbols have no validated pay dates in this table','No 2024+ price or holdout evaluated']}
 MAN.write_text(json.dumps(info,indent=2,default=str)+'\n');print(json.dumps({k:info[k] for k in ('included_events','included_by_symbol','all_vendor_positive_events','not_covered_events','not_covered_by_symbol')},indent=2))
if __name__=='__main__':main()
