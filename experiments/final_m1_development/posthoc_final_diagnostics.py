"""Post-observation diagnostics of the already-opened 2024-2025 sample.

Reconstruct the recorded models, insist on matching model hashes and account
outcomes, then run two momentum baselines and a cost-sensitive resimulation.
This is not an untouched holdout, freeze, approval, or investment advice.
"""
import argparse, hashlib, json, os, platform, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE=Path(__file__).resolve().parent; REPO=HERE.parents[1]
sys.path.insert(0,str(HERE))
from evaluation_data_review import load_verified_panel,sha
import signal_pipeline_review as pipe
from evaluation_account_review import simulate
from evaluation_metrics_review import summarize


def hac_ci(values, lag=3):
    x=np.asarray(values,float); n=len(x); assert n>lag+1 and np.isfinite(x).all()
    e=x-x.mean(); longrun=float(e@e/n)
    for k in range(1,lag+1): longrun+=2*(1-k/(lag+1))*float(e[k:]@e[:-k]/n)
    se=np.sqrt(max(0,longrun)/n)
    return {'n_months':n,'mean':float(x.mean()),'ci95':[float(x.mean()-1.96*se),float(x.mean()+1.96*se)],'nw_lag':lag}


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--inputs',type=Path,required=True); parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
    if a.output.exists(): raise FileExistsError('Output directory exists; preserve original and previous runs')
    cfg=json.loads(a.inputs.read_text()); paths={k:Path(v) for k,v in cfg.items()}; old=json.loads(paths['evaluation_receipt'].read_text()); manifest=json.loads(paths['manifest'].read_text()); amendment=json.loads(paths['amendment'].read_text()); symbols=manifest['universe']
    panel=load_verified_panel(dev_panel=paths['dev_panel'],selection_manifest=paths['manifest'],access_receipt=paths['download_receipt'],holdout_dir=paths['vendor_raw'],split_amendment=amendment)
    captures=[]; rule={}; tsmom={}; model_text={}; model_gain={}; original=pipe.targets_at_decision
    def capture(frame,*,symbols,feature_columns,decision_time,predictor):
        target=original(frame,symbols=symbols,feature_columns=feature_columns,decision_time=decision_time,predictor=predictor)
        ordered=frame.sort_values('symbol',kind='stable').copy(); ordered['lightgbm_score']=np.asarray(predictor.predict(ordered[feature_columns]),float); ordered['decision_date']=pd.Timestamp(decision_time).tz_localize(None).normalize()
        year=2024 if pd.Timestamp(decision_time).tz_localize(None).normalize()<pd.Timestamp('2024-12-31') else 2025
        model_text[year]=predictor.booster_.model_to_string(); model_gain[year]=dict(zip(feature_columns,predictor.booster_.feature_importance(importance_type='gain').tolist()))
        captures.append(ordered[['decision_date','symbol','lightgbm_score','mom_252_skip21','mom_252_full','liquidity63']])
        for name,field in [(rule,'mom_252_skip21'),(tsmom,'mom_252_full')]:
            picks=ordered[(ordered[field]>0)&(ordered.liquidity63>=5_000_000)].sort_values([field,'symbol'],ascending=[False,True],kind='stable').head(5)
            name[pd.Timestamp(decision_time).tz_localize(None).normalize()]={s:.2 for s in picks.symbol}
        return target
    pipe.targets_at_decision=capture
    try: inputs=pipe.prepare(panel,symbols=symbols)
    finally: pipe.targets_at_decision=original
    for year in ['2024','2025']:
        if inputs['fits'][int(year)]['model_sha256'] != old['model_fits'][year]['model_sha256']: raise RuntimeError(f'Model hash mismatch {year}; stop analysis')
        if inputs['fits'][int(year)]['training_values_sha256'] != old['model_fits'][year]['training_values_sha256']: raise RuntimeError(f'Training hash mismatch {year}; stop analysis')
    daily,market,model_decisions=inputs['daily'],inputs['market'],inputs['decisions']
    model=simulate(daily,model_decisions,market,fee_bps=5.)
    saved=pd.read_csv(paths['evaluation_dir']/'LightGBM_risk_C_nav.csv',parse_dates=['date']); actual=model['nav'].copy(); actual['date']=pd.to_datetime(actual.date)
    if not actual.date.equals(saved.date) or not np.allclose(actual.nav,saved.nav,rtol=1e-12,atol=1e-7): raise RuntimeError('5 bps reconstructed NAV differs from original; stop analysis')
    oldtr=pd.read_csv(paths['evaluation_dir']/'LightGBM_risk_C_trades.csv',parse_dates=['date']);newtr=model['trades'].copy();newtr['date']=pd.to_datetime(newtr.date)
    for c in ['date','ticker','side','shares']:
        if not newtr[c].reset_index(drop=True).equals(oldtr[c].reset_index(drop=True)): raise RuntimeError('reconstructed trade sequence differs: '+c)
    output=a.output; output.mkdir(parents=True)

    for year in (2024,2025): (output/f'reconstructed_{year}_lightgbm.txt').write_text(model_text[year])
    scores=pd.concat(captures,ignore_index=True).sort_values(['decision_date','symbol']); scores.to_csv(output/'reconstructed_monthly_predictions.csv',index=False,float_format='%.17g')
    evals={'LightGBM_risk_C':model,'Rule_skip21_risk_C':simulate(daily,rule,market,fee_bps=5.),'TSMOM_full252_risk_C':simulate(daily,tsmom,market,fee_bps=5.)}
    metrics={}
    for name,result in evals.items():
        result['nav'].to_csv(output/(name+'_nav.csv'),index=False,float_format='%.17g');result['trades'].to_csv(output/(name+'_trades.csv'),index=False,float_format='%.17g')
        metrics[name]=summarize(result['nav'],result['trades'])
    costs={}; bench_decisions={d:{'SPY':1.} for d in model_decisions}; equal_decisions={d:{s:.05 for s in symbols} for d in model_decisions}
    for bps in [0,5,10,15,25,50,100,200]:
        costs[str(bps)]={}
        for name,decisions,bench in [('LightGBM_risk_C',model_decisions,None),('Rule_skip21_risk_C',rule,None),('SPY_buyhold',bench_decisions,'SPY_buyhold'),('EqualWeight20_monthly',equal_decisions,'EqualWeight20_monthly')]:
            if bps==5 and name in evals:r=evals[name]
            else:r=simulate(daily,decisions,market,fee_bps=float(bps),benchmark=bench)
            costs[str(bps)][name]=summarize(r['nav'],r['trades'])
            if name=='LightGBM_risk_C':
                r['nav'].to_csv(output/f'LightGBM_cost_{bps}bps_nav.csv',index=False,float_format='%.17g');r['trades'].to_csv(output/f'LightGBM_cost_{bps}bps_trades.csv',index=False,float_format='%.17g')
    # An empirical bracket only: orders are discrete and risk states make the
    # return-versus-cost curve potentially non-monotone.
    bracket=None
    for low,high in zip([0,5,10,15,25,50,100],[5,10,15,25,50,100,200]):
        lo=costs[str(low)]['LightGBM_risk_C']['end_nav']-100_000
        hi=costs[str(high)]['LightGBM_risk_C']['end_nav']-100_000
        if lo>=0 and hi<0:
            l,h=float(low),float(high)
            for _ in range(6):
                mid=(l+h)/2; res=simulate(daily,model_decisions,market,fee_bps=mid)
                costs[f'{mid:g}']={'LightGBM_risk_C':summarize(res['nav'],res['trades'])}
                if res['nav'].nav.iloc[-1]>=100_000:l=mid
                else:h=mid
            bracket=[l,h];break
    # Reconstruct next-open to next-next-open gross labels. Exclude intervals
    # needing a 2026 open and include distributions after entry through exit.
    bars=panel.copy();bars['date']=pd.to_datetime(bars.date); days=pd.DatetimeIndex(sorted(bars.date.unique()));months=pd.Series(days,index=days).groupby(days.to_period('M')).max(); index={s:g.set_index('date').sort_index() for s,g in bars.groupby('symbol')}; records=[]
    for day,group in scores.groupby('decision_date'):
        pos=days.get_loc(day); later=months[months>day]
        if later.empty:continue
        e=pos+1; x=days.get_loc(later.iloc[0])+1
        if e>=len(days) or x>=len(days) or days[x]>pd.Timestamp('2025-12-31'):continue
        for row in group.itertuples(index=False):
            g=index[row.symbol];dist=(g.dividend+g.capital_gain).loc[(g.index>days[e])&(g.index<=days[x])].sum(); label=(g.loc[days[x],'open']+dist)/g.loc[days[e],'open']-1
            records.append({'decision_date':day,'symbol':row.symbol,'entry_date':days[e],'label_end':days[x],'target':float(label),'lightgbm_score':row.lightgbm_score,'rule_score':row.mom_252_skip21,'tsmom_score':row.mom_252_full})
    labels=pd.DataFrame(records);labels.to_csv(output/'reconstructed_completed_monthly_labels.csv',index=False,float_format='%.17g')
    ics={}
    for col in ['lightgbm_score','rule_score','tsmom_score']:
        ic=labels.groupby('decision_date').apply(lambda g:spearmanr(g[col],g.target).statistic,include_groups=False).dropna();ics[col]=hac_ci(ic.values)
    report={'classification':'POST_OBSERVATION_EXPLORATORY_NOT_PRISTINE_HOLDOUT','limitations':['All models, thresholds, and diagnostics are evaluated after observing this sample; selection-adjusted inference is unavailable.','Yahoo historical data and selected universe are not certified PIT; split-basis assumption applies.','Baselines and cost reruns were added after the original evaluation and do not meet the sealed baseline requirement.','2025 model reconstructed; its hash matches the original receipt, not an independently saved original artifact.','Full cost simulations use the same reconstructed monthly predictions, not refitting at each fee; costs can alter fills, cash and risk.'], 'model_hashes_match':True,'training_hashes_match':True,'original_model_5bps_nav_match_atol':1e-7,'original_model_5bps_trade_sequence_match':True,'model_sha256':{str(y):v['model_sha256'] for y,v in inputs['fits'].items()},'period':'2023-12-29 through 2025-12-31','metrics':metrics,'cost_sweep':costs,'zero_profit_cost_bracket_bps':bracket,'training_feature_gain':model_gain,'signal_ic':ics,'labeled_decision_start':str(labels.decision_date.min().date()),'labeled_decision_end':str(labels.decision_date.max().date()),'input_hashes':{k:sha(v) for k,v in paths.items() if v.is_file()},'environment':{'python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'pandas':pd.__version__}}
    report['output_sha256']={p.name:sha(p) for p in sorted(output.iterdir()) if p.is_file()}
    (output/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'metrics':metrics,'cost_sweep':costs,'zero_profit_cost_bracket_bps':bracket,'training_feature_gain':model_gain,'signal_ic':ics},indent=2))
if __name__=='__main__':main()
