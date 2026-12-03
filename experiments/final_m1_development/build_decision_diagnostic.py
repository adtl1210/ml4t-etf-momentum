"""Build development-only target lists; no account trading or performance."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser()
    for name in ('panel','features','predictions','prediction-receipt','output'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise FileExistsError('refusing to overwrite previous output')
    receipt=json.loads(a.prediction_receipt.read_text())
    if sha(a.predictions)!=receipt['predictions_sha256']:raise ValueError('prediction hash mismatch')
    if sha(a.panel)!=receipt['input_sha256'][a.panel.name] or sha(a.features)!=receipt['input_sha256'][a.features.name]:
        raise ValueError('input does not match prediction receipt')
    panel=pd.read_parquet(a.panel); features=pd.read_parquet(a.features)
    pred=pd.read_csv(a.predictions,parse_dates=['date'])
    for frame in (panel,features,pred):
        if frame.empty or frame.date.isna().any() or frame.date.max()>=pd.Timestamp('2024-01-01'):
            raise ValueError('empty, invalid or holdout input')
    if panel.duplicated(['date','symbol']).any() or features.duplicated(['date','symbol']).any() or pred.duplicated(['date','symbol','model']).any():
        raise ValueError('duplicate input rows')
    names=set(panel.symbol);models={'Ridge','LightGBM'}
    if len(names)!=20 or set(features.symbol)!=names or set(pred.model)!=models:raise ValueError('unexpected universe or models')
    panel=panel.sort_values(['symbol','date'],kind='stable').copy()
    panel['liq63']=panel.groupby('symbol')['dollar_volume'].transform(lambda s:s.rolling(63,min_periods=63).median())
    joined=features.merge(panel[['date','symbol','liq63']],on=['date','symbol'],how='left',validate='one_to_one')
    dates=sorted(pred.date.unique()); rows=[]; summary=[]
    for date in dates:
        group=joined[joined.date.eq(date)]
        if set(group.symbol)!=names or not np.isfinite(group.liq63).all():raise ValueError('incomplete liquidity cross-section')
        pg=pred[pred.date.eq(date)]
        for model in models:
            v=pg[pg.model.eq(model)]
            if len(v)!=20 or set(v.symbol)!=names or not np.isfinite(v.prediction).all():raise ValueError('incomplete model predictions')
        for kind,score in [('Rule_skip21','mom_252_skip21'),('TSMOM_full252','mom_252_full'),('Ridge','prediction'),('LightGBM','prediction')]:
            z=group if kind.startswith(('Rule_','TSMOM_')) else group.merge(pg[pg.model.eq(kind)][['symbol','prediction']],on='symbol',validate='one_to_one')
            if not np.isfinite(z[score]).all():raise ValueError('missing score')
            eligible=z[(z[score]>0)&(z.liq63>=5_000_000)].sort_values([score,'symbol'],ascending=[False,True],kind='stable').head(5)
            summary.append({'date':date,'strategy':kind,'selected_count':len(eligible),'target_cash_weight':1.-.2*len(eligible)})
            for r in eligible.itertuples(index=False):
                rows.append({'date':date,'strategy':kind,'symbol':r.symbol,'target_weight':.2,'score':float(getattr(r,score))})
    a.output.mkdir(parents=True)
    path=a.output/'decision_targets.csv';pd.DataFrame(rows).to_csv(path,index=False,float_format='%.17g')
    summary_path=a.output/'decision_summary.csv';pd.DataFrame(summary).to_csv(summary_path,index=False,float_format='%.17g')
    result={'classification':'EXPLORATORY_DECISIONS_ONLY_NOT_TRADES','holdout_used':False,
            'selection':'positive score; liquidity63 >= USD 5m; top five; equal 20% per selected, remaining cash',
            'strategies':['Rule_skip21','TSMOM_full252','Ridge','LightGBM'],
            'tsmom':'252-session own total-return momentum above zero, rank top five; not standalone asset-level regression',
            'input_hashes':{a.panel.name:sha(a.panel),a.features.name:sha(a.features),a.predictions.name:sha(a.predictions)},
            'prediction_receipt_hash':sha(a.prediction_receipt),'decisions_sha256':sha(path),'summary_sha256':sha(summary_path),'selected_rows':len(rows),'decision_months':len(dates),
            'limitations':['No trading/cost/risk implementation or returns','Candidate universe and Yahoo values not PIT certified',
                           'TSMOM and model choices after development observation','Feature inclusion and liquidity source unapproved','No holdout, no independent rerun']}
    (a.output/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':main()
