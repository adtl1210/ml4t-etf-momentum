"""Synthetic rehearsal of four accounts. The caller is responsible for using invented data."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/final_m1_development'))
from signal_candidate import prepare
from evaluation_account_review import simulate
from evaluation_metrics_review import summarize

def run_rehearsal(panel,*,symbols,model,q80,synthetic=False):
    if synthetic is not True: raise ValueError('synthetic rehearsal only; real evaluation runner not approved')
    inputs=prepare(panel,symbols=symbols,model=model,q80=q80)
    bars,market=inputs['daily'],inputs['market']
    md,rd=inputs['model_decisions'],inputs['rule_decisions']
    accounts={'LightGBM_C':simulate(bars,md,market,candidate='C'),
              'Rule_C':simulate(bars,rd,market,candidate='C'),
              'SPY':simulate(bars,{d:{'SPY':1.} for d in md},market,benchmark='SPY_buyhold'),
              'EqualWeight20':simulate(bars,{d:{s:.05 for s in symbols} for d in md},market,benchmark='EqualWeight20_monthly')}
    reference=None;metrics={}
    for name,account in accounts.items():
        dates=account['nav'].date.tolist()
        if reference is None:reference=dates
        if dates!=reference:raise ValueError('account date mismatch')
        metrics[name]=summarize(account['nav'],account['trades'])
    return accounts,metrics
