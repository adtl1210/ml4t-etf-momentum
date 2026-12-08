"""Create an additive Nasdaq-sourced QQQ correction, preserving all old snapshots."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,shutil
import pandas as pd
import build_diagnostic as diag

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'outputs/m2_final_20261201'; SOURCE=BASE/'PROPOSED_REPLACEMENT_NOT_APPROVED'
OUT=BASE/'FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN'
EVIDENCE=ROOT/'results/data_quality/distributions/source_QQQ.csv'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    if OUT.exists():raise SystemExit('Snapshot exists; refuse overwrite')
    prior=json.loads((SOURCE/'candidate_receipt.json').read_text());audit=json.loads((SOURCE/'access_audit.json').read_text())
    source=pd.read_csv(EVIDENCE,dtype={'ex_date':str,'record_date':str,'payable_date':str})
    hit=source[(source.symbol=='QQQ')&(source.ex_date=='2020-09-21')]
    if len(hit)!=1 or abs(float(hit.iloc[0]['amount'])-.38824)>1e-12 or str(hit.iloc[0]['payable_date'])!='2020-10-30':raise ValueError('Source event differs from reviewed evidence')
    OUT.mkdir();raw=OUT/'raw_development';raw.mkdir()
    audit['classification']='FINAL_DEV_CANDIDATE_NOT_FROZEN_QQQ_CORRECTED'; audit['created_utc']=datetime.now(timezone.utc).isoformat()
    correction={}
    for rec in audit['records']:
        symbol=rec['symbol'];src=SOURCE/'raw_development'/f'{symbol}_2006_2023.csv';dst=raw/src.name
        if sha(src)!=rec['sha256']:raise ValueError('Input hash mismatch '+symbol)
        if symbol!='QQQ':shutil.copy2(src,dst)
        else:
            # Edit the one row as text: rewriting the whole CSV through pandas changes float digits in other rows
            # depending on the pandas version (1,802 lines with pandas 3.0.3), which made the file hash platform-dependent.
            lines=src.read_bytes().split(b'\n');head=lines[0].decode().split(',');col=head.index('Dividends')
            hits=[i for i,l in enumerate(lines) if l.startswith(b'2020-09-21,')]
            if len(hits)!=1:raise ValueError('QQQ expected missing event not found')
            cells=lines[hits[0]].decode().split(',')
            if float(cells[col])!=0:raise ValueError('QQQ expected missing event not found')
            cells[col]=repr(float(hit.iloc[0]['amount']));lines[hits[0]]=','.join(cells).encode();dst.write_bytes(b'\n'.join(lines))
            old_lines,new_lines=src.read_bytes().split(b'\n'),dst.read_bytes().split(b'\n')
            if len(old_lines)!=len(new_lines) or sum(x!=y for x,y in zip(old_lines,new_lines))!=1:raise ValueError('QQQ correction changed more than one row')
            frame=pd.read_csv(src);mask=frame.date.eq('2020-09-21')
            before=pd.read_csv(src);after=pd.read_csv(dst)
            pd.testing.assert_frame_equal(before.drop(columns=['Dividends']),after.drop(columns=['Dividends']),check_exact=True)
            pd.testing.assert_series_equal(before.loc[~mask,'Dividends'].reset_index(drop=True),after.loc[~mask,'Dividends'].reset_index(drop=True),check_exact=True)
            correction={'symbol':'QQQ','ex_date':'2020-09-21','old_vendor_amount':0.0,'new_amount':.38824,'record_date':'2020-09-22','payable_date':'2020-10-30',
              'source':'Nasdaq dividend API; previously captured in repo 2026-10-31','source_url':'https://api.nasdaq.com/api/quote/QQQ/dividends?assetclass=etf',
              'source_reference':'https://github.com/adtl1210/ml4t-etf-momentum/blob/2430f8f84f53b843fb2b156d26afc866607bd73f/results/data_quality/distributions/source_QQQ.csv',
              'source_file_sha256':sha(EVIDENCE),'old_file_sha256':sha(src),'new_file_sha256':sha(dst)}
            rec['original_vendor_sha256']=rec['sha256'];rec['sha256']=sha(dst);rec['dividend_events']+=1
            rec['data_correction']='QQQ 2020-09-21 Nasdaq 0.38824; this is not unmodified Yahoo data'
        if symbol!='QQQ' and sha(src)!=sha(dst):raise ValueError('Copy mismatch')
    (OUT/'access_audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    (OUT/'NOT_FINAL.txt').write_text('NOT FROZEN. QQQ manually corrected from cited source; corporate actions, units, payment dates, PIT, and model integration require review. No holdout.\n')
    diag.BASE=OUT;diag.RAW=raw;diag.SYMBOLS=prior['universe']
    panel=diag.make_panel();features=diag.compute(panel)
    if panel.date.max()>=pd.Timestamp('2024-01-01'):raise ValueError('Holdout refusal')
    checks=[]
    for cut in ['2013-12-31','2020-12-31']:
        short=diag.compute(panel[panel.date<=cut].copy());full=features[features.date<=cut].reset_index(drop=True)
        pd.testing.assert_frame_equal(full,short,check_exact=True);checks.append({'cutoff':cut,'match':True})
    monthly=features.loc[features.groupby(features.date.dt.to_period('M'))['date'].transform('max').eq(features.date)]
    outputs={}
    for name,df in [('panel_corrected.parquet',panel),('features_monthly_corrected.parquet',monthly)]:
        p=OUT/name;df.to_parquet(p,index=False);outputs[name]={'sha256':sha(p),'rows':len(df)}
    receipt={'status':'NOT_FROZEN','source_vendor':'Yahoo + one disclosed Nasdaq correction','correction':correction,'universe':prior['universe'],
       'parent_candidate_receipt_sha256':sha(SOURCE/'candidate_receipt.json'),'period':'2006-01-03 through 2023-12-29',
       'holdout_evaluations':0,'prefix_checks':checks,'outputs':outputs,
       'limits':['Other distributions unverified for 18 new ETFs','No-split in vendor response does not certify corporate actions, price/volume units, or PIT vintage',
                 'Breadth uses all20, not final eligible membership','No final labels or final account engine','Source correction pay date 2020-10-30 must be separately incorporated in engine']}
    (OUT/'correction_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
