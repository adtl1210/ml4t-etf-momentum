"""Build the conservative pay-date table for the 20-ETF candidate from M2's issuer/exchange reconciliation.

Source: docs/final_project/evidence/m2_20261204/pay_dates_20.csv (1,259 vendor events whose amounts match State Street,
iShares or Nasdaq within USD 0.001, with record and payable dates; produced by m2_distributions_20.py).
Decision of 4 December 2026 (recorded in PR #19, point 3): release these dates;
every other distribution stays a restricted receivable at the vendor amount.
"""
from pathlib import Path
import hashlib,json
from datetime import datetime,timezone
import pandas as pd

ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'outputs/m2_final_20261201/FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN'
SOURCE=ROOT/'docs/final_project/evidence/m2_20261204/pay_dates_20.csv'
OUT=BASE/'verified_pay_dates.csv';MAN=BASE/'verified_pay_dates_receipt.json'
CUTOFF=pd.Timestamp('2024-01-01');TOL=.001

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 if OUT.exists() or MAN.exists():raise SystemExit('Already exists')
 source=pd.read_csv(SOURCE,parse_dates=['ex_date','record_date','payable_date'])
 if source[['symbol','ex_date']].duplicated().any():raise ValueError('Duplicate source events')
 panel=pd.read_parquet(BASE/'panel_corrected.parquet',columns=['date','symbol','dividend','capital_gain'])
 panel['distribution']=panel.dividend+panel.capital_gain
 amounts=panel.set_index(['symbol','date'])['distribution']
 result=[];excluded=[]
 for r in source.itertuples(index=False):
  reason=None;vendor=amounts.get((r.symbol,r.ex_date))
  if pd.isna(r.ex_date) or pd.isna(r.payable_date) or pd.isna(r.record_date):reason='date_missing'
  elif r.ex_date>=CUTOFF or r.payable_date>=CUTOFF:reason='outside_development_payment_scope'
  elif r.payable_date<r.ex_date or r.payable_date<r.record_date:reason='invalid_date_order'
  elif vendor is None:reason='missing_ex_date_session'
  elif abs(float(vendor)-float(r.vendor_amount))>TOL:reason='panel_amount_mismatch'
  elif abs(float(r.issuer_amount)/float(r.unit_factor_inferred)-float(vendor))>TOL:reason='source_amount_mismatch'
  if reason:excluded.append({'symbol':r.symbol,'ex_date':str(r.ex_date.date()) if pd.notna(r.ex_date) else None,'reason':reason});continue
  result.append({'symbol':r.symbol,'ex_date':r.ex_date.strftime('%Y-%m-%d'),'payable_date':r.payable_date.strftime('%Y-%m-%d'),
     'vendor_amount':float(vendor),'source_amount':float(r.issuer_amount),'unit_factor_inferred':int(r.unit_factor_inferred),'source':r.source})
 df=pd.DataFrame(result).sort_values(['symbol','ex_date']).reset_index(drop=True)
 if df.duplicated(['symbol','ex_date']).any():raise ValueError('duplicate pay-date')
 df.to_csv(OUT,index=False,lineterminator='\n')
 all_events=panel[panel.distribution>0].copy();all_events['ex_date']=all_events.date.dt.strftime('%Y-%m-%d')
 keyed=all_events.merge(df[['symbol','ex_date']],on=['symbol','ex_date'],how='left',indicator=True)
 info={'created_utc':datetime.now(timezone.utc).isoformat(),'status':'RECONCILED_PARTIAL_NOT_PIT_CERTIFIED','source':str(SOURCE.relative_to(ROOT)).replace('\\','/'),
       'source_sha256':sha(SOURCE),'corrected_panel_sha256':sha(BASE/'panel_corrected.parquet'),'pay_dates_sha256':sha(OUT),
       'included_events':len(df),'included_by_symbol':df.groupby('symbol').size().to_dict(),
       'all_vendor_positive_events':len(all_events),'not_covered_events':int(keyed['_merge'].eq('left_only').sum()),
       'not_covered_by_symbol':keyed[keyed['_merge'].eq('left_only')].groupby('symbol').size().to_dict(),
       'excluded_review':excluded,'assumptions':['source historical reconciliation only, not pay-date knowledge timestamp certification',
        'amount agreement tolerance <=0.001 USD/share in vendor units','unit factor x2 for XLB XLE XLK XLU XLY inferred from issuer/vendor ratios (post-2023 split back-adjustment), not an issuer notice',
        'release first modeled session on/after valid pay date','unknown or unvalidated pay dates retained as restricted receivables',
        'events with payment after 2023 kept restricted at development end','VTV VUG and QQQ before 2012-06 have no free independent source and stay restricted','No 2024+ price or holdout evaluated']}
 MAN.write_text(json.dumps(info,indent=2,default=str)+'\n');print(json.dumps({k:info[k] for k in ('included_events','all_vendor_positive_events','not_covered_events','not_covered_by_symbol','excluded_review')},indent=2))
if __name__=='__main__':main()
