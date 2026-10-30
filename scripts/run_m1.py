"""Development-only full M1 ladder. Commit protocol/code before invoking."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,hashlib,sys,subprocess,platform
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from etfmom.dataset import monthly_dataset
from etfmom.features import FEATURES,compute_features
from etfmom.cv import split_fold,summarize_fold
from etfmom.models import fit_models
from etfmom.metrics import newey_west_mean,benjamini_hochberg
from etfmom.volatility_gate import fit_threshold,exposure_multiplier
from etfmom.backtest import MonthlyCashEngine,allocate
from etfmom.inference import sharpe,psr,block_sharpe_ci,expected_max_sr,min_track_record
from etfmom.ledger import log_run

def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()
def ic(g,score='prediction'):
    return 0. if g[score].nunique()<2 or g.target.nunique()<2 else float(g[score].corr(g.target,method='spearman'))
def account_metrics(result):
    n=result['nav'];returns=n.nav.pct_change().fillna(0);dd=n.nav/n.nav.cummax()-1;years=(n.date.iloc[-1]-n.date.iloc[0]).days/365.25
    loss=-returns;threshold=float(loss.quantile(.95));under=dd.lt(-1e-10);longest=under.groupby((~under).cumsum()).sum().max()
    return dict(cagr=float((n.nav.iloc[-1]/100000)**(1/years)-1),total_return=float(n.nav.iloc[-1]/100000-1),sharpe=sharpe(returns),mdd=float(-dd.min()),longest_underwater_sessions=int(longest),var95=threshold,cvar95=float(loss[loss>=threshold].mean()),annual_turnover=float((n.traded_notional/n.nav.shift(1).fillna(100000)).sum()/years),total_cost=float(n.cost.sum()),final_nav=float(n.nav.iloc[-1]),final_dividend_receivables=float(n.distribution_receivables.iloc[-1]),max_name_weight=float(n.max_name_weight.max()),final_risk_stage=int(n.risk_stage.iloc[-1]))

def run():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=ROOT/'results/m1_v3');a=parser.parse_args();out=a.output
    if out.exists() and any(out.iterdir()):raise RuntimeError('Use a new output directory; never overwrite an observed run')
    config=json.loads((ROOT/'setup.yaml').read_text());assert config['holdout']['sealed'] and config['holdout']['evaluations']==0
    if git('status','--porcelain','--','src','scripts','setup.yaml','docs/preregistration.md'):raise RuntimeError('Commit protocol/code before model run')
    out.mkdir(parents=True);tables=out/'tables';tables.mkdir();booster=out/'models';booster.mkdir()
    panel=pd.read_parquet(ROOT/'data/processed/panel.parquet')
    if panel.date.max()>=pd.Timestamp('2024-01-01') or not panel.cash_rate.eq(0).all():raise ValueError('Holdout/cash contract violated')
    daily,monthly=monthly_dataset(panel);monthly.to_csv(tables/'monthly_dataset.csv',index=False)
    lag=compute_features(panel);lag[FEATURES]=lag.groupby('symbol')[FEATURES].shift(1);lag=lag.set_index(['date','symbol'])
    first=split_fold(monthly,2013);tri=[]
    # Diagnostics restricted to earliest inner-training history, no adaptive feature removal.
    for f in FEATURES:
        vals=first['inner_train'].groupby('date').apply(lambda g:ic(g,f),include_groups=False)
        tri.append(dict(feature=f,**newey_west_mean(vals,lag=3),decision='RETAIN_FIXED_SET; diagnostic only'))
    tr=pd.DataFrame(tri);bh=benjamini_hochberg(tr.set_index('feature').p_nw);tr=tr.merge(bh[['p_adj','reject']],left_on='feature',right_index=True);tr.to_csv(tables/'triage.csv',index=False)
    log_run('triage','fixed15','Initial inner train descriptive triage; no feature deletion',notes='After legacy results; not retrospective preregistration')
    predictions=[];searches=[];folds=[];shaps=[];coverage=[]
    for year in range(2013,2024):
        parts=split_fold(monthly,year);outer=parts['outer'];cal=parts['calibration'];fit=parts['final_fit'];folds.append(summarize_fold(parts,year))
        q=fit_threshold(fit.loc[fit.symbol.eq('SPY'),'rvol_21']);models,search=fit_models(parts,config['models'],year);searches.extend(search)
        inner_lag=lag.reindex(pd.MultiIndex.from_frame(outer[['date','symbol']]))[FEATURES].to_numpy()
        for name in ['Zero','HistoricalMean','Rule','Ridge','LightGBM']:
            if name=='Zero':pred=np.zeros(len(outer));cp=np.zeros(len(cal));lp=pred
            elif name=='HistoricalMean':pred=np.full(len(outer),fit.target.mean());cp=np.full(len(cal),fit.target.mean());lp=pred
            elif name=='Rule':pred=outer.mom_252_skip21.to_numpy();cp=cal.mom_252_skip21.to_numpy();lp=lag.reindex(pd.MultiIndex.from_frame(outer[['date','symbol']])).mom_252_skip21.to_numpy()
            else:pred=models[name].predict(outer[FEATURES]);cp=models[name].predict(cal[FEATURES]);lp=models[name].predict(inner_lag)
            resid=np.abs(cal.target.to_numpy()-cp);level=min(1.,np.ceil((len(resid)+1)*.9)/len(resid));radius=float(np.quantile(resid,level,method='higher'))
            coverage.append(dict(year=year,model=name,coverage=float((np.abs(outer.target-pred)<=radius).mean()),radius=radius,n=len(outer),dependence='panel diagnostic'))
            for i,row in enumerate(outer.itertuples()):
                predictions.append(dict(date=row.date,symbol=row.symbol,entry_date=row.entry_date,label_end=row.label_end,year=year,model=name,prediction=pred[i],lag1_prediction=lp[i],target=row.target,liquidity63=row.liquidity63,rvol_63=row.rvol_63,spy_rvol_21=float(outer.loc[outer.symbol.eq('SPY') & outer.date.eq(row.date),'rvol_21'].iloc[0]),threshold=q,lower=pred[i]-radius,upper=pred[i]+radius))
            if name=='LightGBM':
                model=models[name];x=model.named_steps['winsor'].transform(outer[FEATURES]);contrib=model.named_steps['model'].booster_.predict(x,pred_contrib=True)
                assert np.allclose(contrib.sum(axis=1),pred,atol=1e-9)
                for i,row in enumerate(outer.itertuples()):
                    for j,f in enumerate(FEATURES):shaps.append(dict(date=row.date,symbol=row.symbol,feature=f,feature_value=float(x[i,j]),shap=float(contrib[i,j])))
                model.named_steps['model'].booster_.save_model(str(booster/f'lightgbm_{year}.txt'))
        pd.DataFrame(searches).to_csv(tables/'inner_search.csv',index=False)
        log_run('models',f'outer{year}','17Ridge candidates+4Optuna trials; final fit excludes calibration',notes='selectionMAE on inner only; outer annual forecast')
        print('Completed models fold',year,flush=True)
    pred=pd.DataFrame(predictions);pred.to_csv(tables/'predictions.csv',index=False);pd.DataFrame(folds).to_csv(tables/'folds.csv',index=False);pd.DataFrame(coverage).to_csv(tables/'conformal.csv',index=False);pd.DataFrame(shaps).to_csv(tables/'tree_shap.csv',index=False)
    all_ic=[]
    for (name,date),g in pred.groupby(['model','date']):all_ic.append(dict(model=name,date=date,ic=ic(g),lag1_ic=ic(g,'lag1_prediction')))
    ics=pd.DataFrame(all_ic);ics.to_csv(tables/'monthly_ic.csv',index=False)
    summary=pd.DataFrame([dict(model=n,**newey_west_mean(g.ic,lag=3)) for n,g in ics.groupby('model')]);summary.to_csv(tables/'signal_summary.csv',index=False)
    wide=ics.pivot(index='date',columns='model',values='ic');paired=pd.DataFrame([dict(comparison=n+' minus Rule',**newey_west_mean(wide[n]-wide.Rule,lag=3)) for n in ['Ridge','LightGBM']]);paired.to_csv(tables/'paired_ic.csv',index=False)
    engine=MonthlyCashEngine(daily,pred.date.min(),pred.label_end.max());signals={};targets=[]
    for name,g in pred.groupby('model'):
        signals[name]={};signals[name+'_lag1']={}
        for d,cross in g.groupby('date'):
            scale=exposure_multiplier(float(cross.spy_rvol_21.iloc[0]),float(cross.threshold.iloc[0]))
            for field,suffix in [('prediction',''),('lag1_prediction','_lag1')]:
                scores={x.symbol:float(getattr(x,field)) for x in cross.itertuples()};eligible={x.symbol:scores[x.symbol]>0 and x.liquidity63>=5e6 for x in cross.itertuples()}
                weights=allocate(scores,{x.symbol:x.rvol_63 for x in cross.itertuples()},eligible,scale=scale)
                signals[name+suffix][pd.Timestamp(cross.entry_date.iloc[0])]=weights
                if not suffix:targets.append(dict(model=name,date=d,entry_date=cross.entry_date.iloc[0],gate_multiplier=scale,weights=json.dumps(weights,sort_keys=True)))
    pd.DataFrame(targets).to_csv(tables/'targets.csv',index=False)
    dates=signals['Rule'].keys();signals['SPY_BH']={d:{'SPY':1.} for d in dates};signals['SixtyForty']={d:{'SPY':.6,'IEF':.4} for d in dates};signals['EqualWeight']={d:{s:.2 for s in config['universe']} for d in dates}
    results={};headline=[]
    for name,sig in signals.items():
        switches=[True,False] if name in ['Rule','Ridge','LightGBM'] else [False]
        for enabled in switches:
            tag=name+('_kill' if enabled else '_plain');bench=name in ['SPY_BH','SixtyForty','EqualWeight']
            res=engine.run(sig,per_leg_bps=5.,kill_switch=enabled,max_name_target=1. if bench else .5);results[tag]=res
            for part in ['nav','trades','events']:res[part].to_csv(out/f'{tag}_{part}.csv',index=False)
            headline.append(dict(variant=tag,**account_metrics(res)))
            log_run('portfolio',tag,'Frozen score mapping and5bps cash0 account',notes='Restricted dividend receivables; development only')
            print('Completed account',tag,flush=True)
    head=pd.DataFrame(headline);head.to_csv(tables/'headline.csv',index=False)
    # Full path cost replay, not post-hoc subtraction.
    costrows=[]
    for name in ['Rule','Ridge','LightGBM','EqualWeight']:
        for bps in config['reporting']['cost_sweep_bps']:
            res=engine.run(signals[name],per_leg_bps=bps,kill_switch=name!='EqualWeight')
            costrows.append(dict(model=name,bps=bps,**account_metrics(res)))
        print('Completed cost sweep',name,flush=True)
    cost=pd.DataFrame(costrows);cost.to_csv(tables/'cost_sweep.csv',index=False)
    breakeven=[]
    for name in ['Rule','Ridge','LightGBM']:
        own=cost[cost.model.eq(name)].set_index('bps');ref=cost[cost.model.eq('EqualWeight')].set_index('bps')
        for criterion,values in [('net_CAGR_zero',own.cagr),('excess_CAGR_vs_EW_same_cost',own.cagr-ref.cagr)]:
            crossing=values[values.le(0)]
            hi=float(crossing.index.min()) if len(crossing) else None
            lo=float(values.index[values.index<hi].max()) if hi is not None and hi>0 else hi
            breakeven.append(dict(model=name,criterion=criterion,lower_bps=lo,upper_bps=hi,status='no positive cost advantage at0bps' if hi==0 else ('not reached through50bps' if hi is None else 'full-replay grid bracket; no interpolated point'),monotone=bool(values.diff().dropna().le(1e-9).all())))
    pd.DataFrame(breakeven).to_csv(tables/'break_even.csv',index=False)
    infer=[];base_returns={n:r['nav'].nav.pct_change().fillna(0).to_numpy() for n,r in results.items() if n in ['Rule_kill','Ridge_kill','LightGBM_kill']}
    variance=float(np.var([sharpe(v,periods=1) for v in base_returns.values()],ddof=1))
    for name,returns in base_returns.items():
        ci=block_sharpe_ci(returns);mintrl=min_track_record(returns)
        for n_eff in [1,5,10,20,50]:
            benchmark=expected_max_sr(variance,n_eff)
            infer.append(dict(variant=name,n_eff_assumed=n_eff,dsr_sensitivity=psr(returns,benchmark),iid_psr_zero=psr(returns),sharpe_low=ci[0],sharpe_high=ci[1],mintrl_sessions_iid=mintrl,reference_sr_daily=benchmark,status='heuristic DSR sensitivity; Neff and independence unresolved; blockCI separate'))
    pd.DataFrame(infer).to_csv(tables/'inference.csv',index=False)
    selected='Rule'
    for name in ['Ridge','LightGBM']:
        pair=paired.loc[paired.comparison.eq(name+' minus Rule')].iloc[0];a=head.loc[head.variant.eq(name+'_kill')].iloc[0];b=head.loc[head.variant.eq('Rule_kill')].iloc[0]
        if pair.ci_low>0 and a.sharpe>=b.sharpe+.05 and a.total_return>0:
            if selected=='Rule' or a.annual_turnover<float(head.loc[head.variant.eq(selected+'_kill'),'annual_turnover'].iloc[0]):selected=name
    receipt=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),protocol_commit=git('rev-parse','HEAD'),M2_commit=config['data']['source_commit'],setup_sha256=hashlib.sha256((ROOT/'setup.yaml').read_bytes()).hexdigest(),panel_sha256=hashlib.sha256((ROOT/'data/processed/panel.parquet').read_bytes()).hexdigest(),input_csv_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'data/raw/development').glob('*.csv'))},environment={'python':sys.version,'platform':platform.platform()},ridge_inner_fits=187,optuna_trials=44,final_ml_fits=22,holdout_accessed=False,holdout_evaluations=0,cash_interest=0,archive_target_used=False,IRX_used=False,selected_for_future_freeze=selected,freeze_ready=False,limitations=config['remaining_gates'])
    (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    log_run('inference','DSR_sensitivity','Block bootstrap,DSR sensitivity and full-replay cost brackets',notes='Neff unresolved; no certified DSR')
    print(head[['variant','cagr','sharpe','mdd']].to_string(index=False));print('Candidate for future freeze:',selected)
if __name__=='__main__':run()
