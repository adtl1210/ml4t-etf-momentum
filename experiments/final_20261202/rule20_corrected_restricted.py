"""DEVELOPMENT-ONLY diagnostic: provisional 20-equity Rule and SPY control.

Not the final dynamic-risk strategy. Uses historic fixed latched engine, restricted
receivables, and provisional Yahoo units. Does not access 2024+ or fit ML models.
"""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
REPO=ROOT
from paydate_engine.etfmom.backtest import MonthlyCashEngine

BASE=ROOT/'outputs/m2_final_20261201/FINAL_DEV_CANDIDATE_QQQ_CORRECTED_NOT_FROZEN'
OUT=ROOT/'outputs/m2_final_20261201/RULE20_CORRECTED_RESTRICTED_MAIN'
CUTOFF=pd.Timestamp('2024-01-01')

def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def choose_top_five(rows):
    eligible=rows[(rows.mom_252_skip21>0)&(rows.liquidity63>=5_000_000)]
    return eligible.sort_values(['mom_252_skip21','symbol'],ascending=[False,True],kind='stable').head(5).symbol.tolist()
def summary(nav,trades):
    v=nav.nav.astype(float); rets=pd.concat([pd.Series([100000.]),v.reset_index(drop=True)],ignore_index=True).pct_change().dropna(); years=len(v)/252
    return {'sessions':len(v),'start_nav_usd':100000.,'end_nav_usd':float(v.iloc[-1]),
            'total_return':float(v.iloc[-1]/100000.-1),'cagr':float((v.iloc[-1]/100000.)**(1/years)-1),
            'daily_sharpe_zero_cash':float(rets.mean()/rets.std(ddof=1)*np.sqrt(252)) if rets.std(ddof=1)>0 else None,
            'max_drawdown':float((1-v/v.cummax().clip(lower=100000.)).max()),'mean_gross_exposure':float(nav.gross_exposure.mean()),
            'total_cost_usd':float(nav.cost.sum()),'trades':len(trades),'end_risk_stage':int(nav.risk_stage.iloc[-1]),
            'end_restricted_dividend_claim_usd':float(nav.distribution_receivables.iloc[-1])}

def main():
    if OUT.exists():raise SystemExit('Refusing to overwrite prior evidence')
    panel_path=BASE/'panel_corrected.parquet';features_path=BASE/'features_monthly_corrected.parquet'; receipt=json.loads((BASE/'correction_receipt.json').read_text())
    for path in [panel_path,features_path]:
        if hashfile(path)!=receipt['outputs'][path.name]['sha256']:raise ValueError('Input hash mismatch')
    panel=pd.read_parquet(panel_path);features=pd.read_parquet(features_path)
    if panel.date.max()>=CUTOFF or features.date.max()>=CUTOFF:raise ValueError('Holdout data forbidden')
    if panel.duplicated(['date','symbol']).any() or features.duplicated(['date','symbol']).any():raise ValueError('Duplicate rows')
    if len(receipt['universe'])!=20:raise ValueError('Expected proposed 20 instruments')
    panel=panel.sort_values(['symbol','date']).copy()
    panel['liquidity63']=panel.groupby('symbol',sort=False)['dollar_volume'].transform(lambda x:x.rolling(63,min_periods=63).median())
    panel['adv20_shares']=panel.groupby('symbol',sort=False)['volume'].transform(lambda x:x.rolling(20,min_periods=20).mean())
    spy=panel.loc[panel.symbol=='SPY',['date','ret_cc']].set_index('date')
    spy['vol21']=spy.ret_cc.rolling(21,min_periods=21).std(ddof=1)*np.sqrt(252)
    dates=pd.DatetimeIndex(sorted(panel.date.unique()));date_next=pd.Series(dates[1:].to_numpy(),index=dates[:-1])
    monthly=features.merge(panel[['date','symbol','liquidity63']],on=['date','symbol'],validate='one_to_one')
    folds=pd.read_csv(REPO/'results/m1_v3/tables/folds.csv',parse_dates=['final_fit_start','final_fit_end'])
    signals={};thresholds=[];decisions=[]
    for f in folds.itertuples():
        if f.year<2013 or f.year>2023:continue
        training=monthly[(monthly.symbol=='SPY')&(monthly.date.between(f.final_fit_start,f.final_fit_end))].date
        trainvol=spy.loc[spy.index.isin(training),'vol21']
        if len(trainvol)<24 or trainvol.isna().any():raise ValueError('Insufficient training volatility')
        q=float(trainvol.quantile(.8,interpolation='linear'))
        thresholds.append({'year':f.year,'training_start':str(f.final_fit_start.date()),'training_end':str(f.final_fit_end.date()),'observations':len(trainvol),'q80':q})
        for day,g in monthly[monthly.date.dt.year.eq(f.year)].groupby('date',sort=True):
            if day not in date_next:continue
            entry=pd.Timestamp(date_next.loc[day]); vol=float(spy.loc[day,'vol21'])
            if not np.isfinite(vol):raise ValueError('Missing decision vol')
            chosen=choose_top_five(g);gate=.5 if vol>q else 1.
            signals[entry]={s:.2*gate for s in chosen}
            decisions.append({'decision':str(day.date()),'entry':str(entry.date()),'chosen':','.join(chosen),'n':len(chosen),'vol':vol,'q80':q,'gate':gate})
    if not signals:raise ValueError('No signals')
    start=min(signals); prior=dates[dates.get_indexer([start])[0]-1];end=pd.Timestamp('2023-12-29')
    if start!=pd.Timestamp('2013-02-01') or prior!=pd.Timestamp('2013-01-31'):raise ValueError('Unexpected start; review calendar')
    engine_panel=panel.rename(columns={'symbol':'ticker'}).copy();engine_panel['distribution']=engine_panel.dividend+engine_panel.capital_gain
    pay_path=BASE/'verified_pay_dates.csv'
    pay_receipt=json.loads((BASE/'verified_pay_dates_receipt.json').read_text())
    if hashfile(pay_path)!=pay_receipt['pay_dates_sha256'] or hashfile(panel_path)!=pay_receipt['corrected_panel_sha256']:
        raise ValueError('Pay-date or panel hash mismatch')
    pdays=pd.read_csv(pay_path,parse_dates=['ex_date','payable_date'])
    if pdays.duplicated(['symbol','ex_date']).any() or (pdays.ex_date>=CUTOFF).any() or (pdays.payable_date>=CUTOFF).any():
        raise ValueError('Invalid pay-date table')
    pay_dates={(r.symbol,r.ex_date.date()):r.payable_date.date() for r in pdays.itertuples(index=False)}
    # Coordinator-selected primary convention: all dividends remain restricted.
    engine=MonthlyCashEngine(engine_panel,start,end,{})
    equal_signals={day:{s:.05 for s in receipt['universe']} for day in signals}
    scenarios={'Rule20_fixed_latched':(signals,True,.2),'Rule20_no_drawdown':(signals,False,.2),
               'SPY_buyhold':({start:{'SPY':1.}},False,1.),'EqualWeight20_monthly':(equal_signals,False,.05)}
    OUT.mkdir();(OUT/'NOT_FINAL.txt').write_text('EXPLORATORY development, QQQ corrected; all dividends restricted uniformly; not final dynamic risk or accepted PIT data. No holdout.\n')
    results={}
    for name,(target,risk,cap) in scenarios.items():
        res=engine.run(target,per_leg_bps=5.,kill_switch=risk,max_name_target=cap,
                       seed_previous_close=True,liquidate_at_end=False,expected_prior_session=prior)
        for k in ['nav','trades','events']:res[k].to_csv(OUT/f'{name}_{k}.csv',index=False)
        results[name]=summary(res['nav'],res['trades'])
        print(name,'complete',flush=True)
    pd.DataFrame(decisions).to_csv(OUT/'decisions.csv',index=False)
    metadata={'classification':'EXPLORATORY_DEVELOPMENT_NOT_FINAL','model':'momentum rule only; not Ridge/LightGBM; no dynamic recovery risk',
      'period':'2013-02-01 through 2023-12-29; decision 2013-01-31, next open; 2023-12 decision omitted',
      'candidate_universe':receipt['universe'],'candidate_receipt_sha256':hashfile(BASE/'correction_receipt.json'),
      'inputs':{p.name:hashfile(p) for p in [panel_path,features_path]},'fold_file_sha256':hashfile(REPO/'results/m1_v3/tables/folds.csv'),
      'engine_reference':'isolated copy of ce95dac, modified dividend ledger; not published or independently reviewed',
      'pay_dates_sha256':hashfile(pay_path),'pay_date_coverage':{'validated_events_available_but_unused':pay_receipt['included_events'],'unvalidated_events':pay_receipt['not_covered_events'],'policy':'all dividends remain restricted for every scenario'},
      'vol_training':thresholds,'max_target':.2,'fee_bps_per_side':5,'kill':'strict latched old midterm 5/10/15/20; no restart',
      'data_limitations':['Yahoo historical OHLC/volume unit and point-in-time vintage not verified','All dividend receivables remain restricted for all scenarios; SPY does not reinvest distributions, materially limiting real-world comparability','QQQ 2020-09-21 distribution corrected from Nasdaq in a separate versioned snapshot','Other ETF dividend completeness not independently verified','Survivor-selected universe','Mean dollar-volume filter and share capacity depend on unverified volume convention','Candidate roster adopted for trial but not team freeze'],
      'no_future_price':True,'holdout_evaluations':0,'results':results}
    (OUT/'receipt.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print(json.dumps(results,indent=2),flush=True)
if __name__=='__main__':main()
