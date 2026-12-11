"""Read-only verification of the post-observation diagnostic output."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('original_receipt',type=Path);a=p.parse_args()
r=json.loads((a.directory/'receipt.json').read_text());original=json.loads(a.original_receipt.read_text())
for name,h in r['output_sha256'].items():assert hashlib.sha256((a.directory/name).read_bytes()).hexdigest()==h,name
for year in ['2024','2025']:
 assert hashlib.sha256((a.directory/f'reconstructed_{year}_lightgbm.txt').read_bytes()).hexdigest()==original['model_fits'][year]['model_sha256']
for name in ['LightGBM_risk_C','SPY_buyhold','EqualWeight20_monthly']:
 for field in ['end_nav','sharpe_daily_annualized_cash0','max_drawdown','total_cost']:
  assert np.isclose(r['cost_sweep']['5'][name][field],original['metrics'][name][field],atol=1e-7,rtol=1e-12),(name,field)
labels=pd.read_csv(a.directory/'reconstructed_completed_monthly_labels.csv',parse_dates=['decision_date','entry_date','label_end'])
assert len(labels)==460 and labels.decision_date.nunique()==23 and (labels.entry_date>labels.decision_date).all() and (labels.label_end>labels.entry_date).all() and labels.label_end.max()<=pd.Timestamp('2025-12-31')
for score in ['lightgbm_score','rule_score','tsmom_score']:
 v=labels.groupby('decision_date').apply(lambda g:spearmanr(g[score],g.target).statistic,include_groups=False)
 assert np.isclose(v.mean(),r['signal_ic'][score]['mean'],atol=1e-13)
for n in ['LightGBM_risk_C','Rule_skip21_risk_C','TSMOM_full252_risk_C']:
 x=pd.read_csv(a.directory/(n+'_nav.csv'));t=pd.read_csv(a.directory/(n+'_trades.csv'))
 assert np.allclose(x.nav,x.cash+x.receivables+x.dividend_claim+x.position_value,atol=1e-6)
 assert np.allclose(t.cost,t.notional*.0005,atol=1e-8) and (x.cash>=-1e-7).all()
 assert np.isclose(x.nav.iloc[-1],r['metrics'][n]['end_nav'],atol=1e-7)
l,h=r['zero_profit_cost_bracket_bps']; assert r['cost_sweep'][f'{l:g}']['LightGBM_risk_C']['end_nav']>=100000 and r['cost_sweep'][f'{h:g}']['LightGBM_risk_C']['end_nav']<100000
print('PASS: output hashes, reconstructed models, 5bps original benchmarks, IC inputs, NAV/fee identities, and zero-profit bracket')
