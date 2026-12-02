"""Same-operator structural checks only; not independent or PIT certification."""
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'outputs/m2_final_20261201/RULE20_PARTIAL_PAYDATE_DIAGNOSTIC'
r=json.loads((OUT/'receipt.json').read_text());d=pd.read_csv(OUT/'decisions.csv',parse_dates=['decision','entry']);checks={};event_summary={}
checks['decision_before_entry_and_no_holdout']=bool((d.decision<d.entry).all() and d.entry.lt('2024-01-01').all())
checks['top5_and_gate']=bool(d.n.between(0,5).all() and d.gate.isin([.5,1.]).all())
checks['monthly_unique']=not d.decision.dt.to_period('M').duplicated().any()
for name in r['results']:
 nav=pd.read_csv(OUT/f'{name}_nav.csv',parse_dates=['date']);trades=pd.read_csv(OUT/f'{name}_trades.csv',parse_dates=['date'])
 events=pd.read_csv(OUT/f'{name}_events.csv',parse_dates=['date']);events['amount']=pd.to_numeric(events.amount,errors='coerce')
 checks[f'{name}_dates']=bool(nav.date.is_monotonic_increasing and not nav.date.duplicated().any() and nav.date.max()<pd.Timestamp('2024-01-01'))
 checks[f'{name}_nav_cash_gross']=bool(np.isfinite(nav.nav).all() and (nav.nav>0).all() and (nav.cash>=-1e-7).all() and (nav.gross_exposure<=1+1e-8).all())
 checks[f'{name}_cost']=bool(abs(nav.cost.sum()-trades.cost.sum())<1e-6 and np.allclose(trades.cost,trades.notional*.0005,rtol=1e-11,atol=1e-8))
 checks[f'{name}_final_nav']=bool(abs(nav.nav.iloc[-1]-r['results'][name]['end_nav_usd'])<1e-7)
 rec=events[events.kind.isin(['verified_dividend_receivable','unverified_dividend_receivable_no_release'])].groupby('date').amount.sum()
 paid=events[events.kind.eq('verified_dividend_paid')].groupby('date').amount.sum()
 date_index=nav.date;expected=rec.reindex(date_index,fill_value=0).to_numpy().cumsum()-paid.reindex(date_index,fill_value=0).to_numpy().cumsum()
 checks[f'{name}_receivables_identity']=bool(np.allclose(expected,nav.distribution_receivables.to_numpy(),rtol=1e-11,atol=1e-6))
 event_summary[name]={'verified_paid_count':int(events.kind.eq('verified_dividend_paid').sum()),
  'verified_paid_usd':float(events.loc[events.kind.eq('verified_dividend_paid'),'amount'].sum()),
  'unverified_receivable_count':int(events.kind.eq('unverified_dividend_receivable_no_release').sum()),
  'final_restricted_usd':float(nav.distribution_receivables.iloc[-1])}
out={'classification':'SAME_OPERATOR_STRUCTURAL_ONLY','all_checks_passed':all(checks.values()),'checks':checks,'event_summary':event_summary,
 'limits':['No validation of corporate-action source truth or actual payment timeliness','No independent rerun','Does not validate full economic fairness or dynamic risk','Partial pay-date coverage differs across assets','No holdout evaluated'],
 'receipt_sha256':hashlib.sha256((OUT/'receipt.json').read_bytes()).hexdigest()}
(OUT/'structural_check.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if not all(checks.values()):raise SystemExit(1)
