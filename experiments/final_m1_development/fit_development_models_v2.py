"""Exploratory 20-ETF model predictions; not a final protocol or a backtest."""
import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path
import lightgbm as lgb
import numpy as np
import pandas as pd
import sklearn
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from etfmom.labels import compute_labels
from cv_time_v2 import split_fold_v2 as split_fold


def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def make_model(kind, candidate):
    if kind == 'Ridge':
        return make_pipeline(SimpleImputer(strategy='median', keep_empty_features=True), StandardScaler(), Ridge(alpha=candidate))
    return lgb.LGBMRegressor(objective='regression_l1', n_estimators=120, learning_rate=.03,
        max_depth=3, num_leaves=7, min_child_samples=candidate, random_state=17,
        n_jobs=1, deterministic=True, force_col_wise=True, verbosity=-1)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--panel',type=Path,required=True)
    parser.add_argument('--features',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists(): raise FileExistsError('Refusing to overwrite a run')
    panel=pd.read_parquet(args.panel); features=pd.read_parquet(args.features)
    for name,frame in [('panel',panel),('features',features)]:
        if frame.empty or frame.date.isna().any() or frame.date.max()>=pd.Timestamp('2024-01-01'):
            raise ValueError(f'{name}: missing/holdout date')
        if frame.duplicated(['date','symbol']).any(): raise ValueError('duplicate panel keys')
    if not panel.cash_rate.eq(0).all(): raise ValueError('cash0 required')
    if len(panel.symbol.unique())!=20 or set(panel.symbol)!=set(features.symbol):raise ValueError('wrong universe')
    cols=[x for x in features.columns if x not in ('date','symbol')]
    if len(cols)!=20:raise ValueError('expected 20 candidates')
    data=compute_labels(panel).merge(features,on=['date','symbol'],how='left',validate='one_to_one',indicator=True)
    if not data['_merge'].eq('both').all():raise ValueError('missing monthly feature row')
    data=data.drop(columns='_merge')
    data=data.replace([np.inf,-np.inf],np.nan).sort_values(['date','symbol'],kind='stable')
    records=[]; choices=[]
    for year in range(2013,2024):
        blocks=split_fold(data,year)
        for kind,candidates in [('Ridge',[.1,10.,1000.]),('LightGBM',[20,60])]:
            scores=[]
            for candidate in candidates:
                model=make_model(kind,candidate)
                train=blocks['inner_train'];val=blocks['inner_validation']
                model.fit(train[cols],train.target)
                pred=model.predict(val[cols]); score=float(np.sqrt(mean_squared_error(val.target,pred)))
                scores.append({'parameter':candidate,'rmse':score})
            chosen=min(scores,key=lambda x:(x['rmse'],x['parameter']))
            model=make_model(kind,chosen['parameter']);fit=blocks['final_fit'];outer=blocks['outer']
            model.fit(fit[cols],fit.target); pred=model.predict(outer[cols])
            if not np.isfinite(pred).all():raise ValueError('nonfinite prediction')
            choices.append({'year':year,'model':kind,'candidate_scores':scores,'selected':chosen['parameter'],
                            'criterion':'inner validation monthly-row RMSE; tie lower parameter',
                            'training_end':str(train.label_end.max().date()),'validation_start':str(val.date.min().date()),
                            'risk_fit_label_end':str(blocks['risk_fit'].label_end.max().date()),'risk_first_decision':str(blocks['risk_validation'].date.min().date()),'final_fit_label_end':str(fit.label_end.max().date()),'outer_first_decision':str(outer.date.min().date())})
            for row,value in zip(outer.itertuples(index=False),pred):
                records.append({'year':year,'date':row.date,'symbol':row.symbol,'model':kind,'prediction':float(value),'target':float(row.target)})
    args.output.mkdir(parents=True)
    out=args.output/'predictions.csv';pd.DataFrame(records).to_csv(out,index=False,float_format='%.17g')
    receipt={'classification':'EXPLORATORY_DEVELOPMENT_ONLY_NOT_FINAL', 'holdout_used':False,
             'objective':'monthly gross total-return prediction; cash0; no backtest or cost netting',
             'protocol_status':'v2 exploratory after prior development observations; model tuning precedes independent-in-time risk selection',
             'input_sha256':{args.panel.name:digest(args.panel),args.features.name:digest(args.features)},
             'predictions_sha256':digest(out),'prediction_rows':len(records),'trials':choices,
             'environment':{'python':sys.version,'platform':platform.platform(),'sklearn':sklearn.__version__,'lightgbm':lgb.__version__,'pandas':pd.__version__,'numpy':np.__version__},
             'limits':['No trading backtest, risk or benchmark comparison','Inputs not PIT certified or M2 accepted',
                       'Lookback/candidate features not final','Historical returns already observed; not untouched test',
                       'LightGBM cross-platform reproducibility unresolved','No participant signoff']}
    (args.output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'prediction_rows':len(records),'models':['Ridge','LightGBM'],'receipt':str(args.output/'receipt.json')},indent=2))

if __name__=='__main__':main()

