"""Stage a proposed replacement universe for diagnostics; not team-approved."""
from pathlib import Path
import hashlib,json,shutil
import pandas as pd
import build_diagnostic as diag

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'outputs/m2_final_20261201'
OUT=BASE/'PROPOSED_REPLACEMENT_NOT_APPROVED'
REPLACE={'RSP':'IWB','IJR':'IWN','IJK':'VUG','XLF':'VTV'}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    if OUT.exists():raise SystemExit('Output exists; refuse to overwrite')
    original=json.loads((BASE/'access_audit.json').read_text())
    backups=[json.loads((BASE/f/'access_audit.json').read_text()) for f in ('backup_candidates','backup_candidates_round2')]
    by_symbol={r['symbol']:(r,BASE/'raw_development') for r in original['records']}
    for name,receipt in zip(('backup_candidates','backup_candidates_round2'),backups):
        for rec in receipt['records']:
            if rec['symbol'] in REPLACE.values():by_symbol[rec['symbol']]=(rec,BASE/name/'raw_development')
    universe=[REPLACE.get(s,s) for s in diag.SYMBOLS]
    if len(universe)!=20 or len(set(universe))!=20:raise ValueError('invalid candidate roster')
    OUT.mkdir();(OUT/'raw_development').mkdir()
    out_records=[]
    for symbol in universe:
        rec,src=by_symbol[symbol]
        if rec['status']!='SUCCESS' or rec['missing_nyse_sessions'] or rec['bad_ohlcv_rows'] or rec['zero_volume_rows'] or rec['split_events']:
            raise ValueError(f'{symbol}: basic or split-event audit failed')
        source=src/f'{symbol}_2006_2023.csv';dest=OUT/'raw_development'/source.name
        if sha(source)!=rec['sha256']:raise ValueError(f'{symbol}: hash mismatch')
        shutil.copy2(source,dest);out_records.append(rec)
    receipt={'status':'COMPLETE','success_count':20,'classification':'PROPOSED_REPLACEMENT_NOT_APPROVED','replacements':REPLACE,'records':out_records}
    (OUT/'access_audit.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (OUT/'NOT_FOR_BACKTEST.txt').write_text('Proposed universe only. Not accepted for backtest: vendor vintages, dividend/corporate-action completeness, execution units and breadth eligibility unverified.\n')
    diag.BASE=OUT;diag.RAW=OUT/'raw_development';diag.SYMBOLS=universe
    panel=diag.make_panel();features=diag.compute(panel)
    checks=[]
    for cut in ['2013-12-31','2020-12-31']:
        recomputed=diag.compute(panel[panel.date<=cut].copy())
        pd.testing.assert_frame_equal(features[features.date<=cut].reset_index(drop=True),recomputed,check_exact=True)
        checks.append({'cutoff':cut,'exact_prefix_match':True})
    monthly=features.loc[features.groupby(features.date.dt.to_period('M'))['date'].transform('max').eq(features.date)].copy()
    outputs={}
    for name,df in [('panel_candidate.parquet',panel),('features_monthly_candidate.parquet',monthly)]:
        p=OUT/name;df.to_parquet(p,index=False);outputs[name]={'sha256':sha(p),'rows':len(df)}
    summary={'classification':'PROPOSED_ONLY_NOT_FOR_BACKTEST','universe':universe,'replacements':REPLACE,
      'dates':'2006-01-03 to 2023-12-29','holdout_accessed':False,'split_events_in_requested_period':0,
      'total_monthly_rows':len(monthly),'fully_populated_feature_rows':int(monthly[diag.FEATURES].notna().all(axis=1).sum()),
      'prefix_checks':checks,'outputs':outputs,
      'limitations':['No team roster approval','No split reported is not absence of all corporate actions','Raw price volume conventions and later adjustments not verified','QQQ missing distribution remains unresolved','Breadth uses all candidates, not final eligibility','No model, labels, executed trades or holdout']}
    (OUT/'candidate_receipt.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
