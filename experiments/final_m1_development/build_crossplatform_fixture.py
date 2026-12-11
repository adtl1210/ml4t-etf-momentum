"""Post-observation feature-prefix and fixed-input prediction audit.

This uses an already-opened snapshot. Prefix checks demonstrate algorithmic
invariance under that one fixed vintage, not source publication-time validity.
The output shares derived features, never raw vendor prices or credentials.
"""
import argparse,json,sys,platform,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from evaluation_data_review import load_verified_panel
import signal_pipeline_review as pipe

def main():
 p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():raise FileExistsError(a.output)
 cfg=json.loads(a.inputs.read_text());paths={k:Path(v) for k,v in cfg.items()};manifest=json.loads(paths['manifest'].read_text());old=json.loads(paths['evaluation_receipt'].read_text());amend=json.loads(paths['amendment'].read_text());symbols=manifest['universe']
 panel=load_verified_panel(dev_panel=paths['dev_panel'],selection_manifest=paths['manifest'],access_receipt=paths['download_receipt'],holdout_dir=paths['vendor_raw'],split_amendment=amend)
 data=panel.copy().sort_values(['symbol','date'],kind='stable').reset_index(drop=True);data['date']=pd.to_datetime(data.date)
 data['ret_cc']=data.groupby('symbol',sort=False).apply(lambda g:(g.close+g.dividend+g.capital_gain)/g.close.shift(1)-1,include_groups=False).reset_index(level=0,drop=True).sort_index()
 features=pipe.diag.compute(data);columns=pipe.diag.FEATURES
 cutoffs=['2010-12-31','2013-12-31','2016-12-30','2020-12-31','2023-12-29','2024-06-28','2024-12-31','2025-06-30','2025-11-28'];checks=[]
 for cutoff in cutoffs:
  d=pd.Timestamp(cutoff);prefix=pipe.diag.compute(data[data.date<=d].copy());a1=features[features.date.eq(d)].sort_values('symbol').reset_index(drop=True);a2=prefix[prefix.date.eq(d)].sort_values('symbol').reset_index(drop=True)
  if len(a1)!=20:raise RuntimeError('incomplete cutoff')
  pd.testing.assert_frame_equal(a1,a2,check_exact=True)
  checks.append({'decision_close':cutoff,'etfs':len(a1),'features_each':len(columns),'exact_same_vintage_match':True})
 captured=[];orig=pipe.targets_at_decision
 def capture(frame,*,symbols,feature_columns,decision_time,predictor):
  targets=orig(frame,symbols=symbols,feature_columns=feature_columns,decision_time=decision_time,predictor=predictor)
  q=frame.sort_values('symbol',kind='stable');score=np.asarray(predictor.predict(q[feature_columns]),float);day=pd.Timestamp(decision_time).tz_localize(None).normalize()
  for row,v in zip(q.itertuples(index=False),score):
   rec=row._asdict(); captured.append({'date':str(day.date()),'symbol':rec['symbol'],'features_hex':[float(rec[c]).hex() for c in feature_columns], 'liquidity63_hex':float(rec['liquidity63']).hex(),'score_hex':float(v).hex(),'chosen':rec['symbol'] in targets})
  return targets
 pipe.targets_at_decision=capture
 try: prepared=pipe.prepare(panel,symbols=symbols)
 finally:pipe.targets_at_decision=orig
 for year in ['2024','2025']:
  for k in ['model_sha256','training_values_sha256']:
   if prepared['fits'][int(year)][k]!=old['model_fits'][year][k]:raise RuntimeError('original fit mismatch '+year+' '+k)
 a.output.mkdir(parents=True);fixture={'classification':'DERIVED_POST_OBSERVATION_FIXED_INPUT_FEATURES_NOT_RAW_PIT_CERTIFIED','feature_order':columns,'rows':captured,'model_sha256':{y:old['model_fits'][y]['model_sha256'] for y in ['2024','2025']},'interpretation':'Same binary feature values tested against same reconstructed model; this does not test vendor/PIT or full feature and training reproducibility.'}
 (a.output/'fixed_input_features.json').write_text(json.dumps(fixture,separators=(',',':'))+'\n')
 receipt={'classification':'SAME_SNAPSHOT_PREFIX_INVARIANCE_NOT_PIT_CERTIFICATION','prefix_tests':checks,'feature_rows_for_crossplatform':len(captured),'models_match_original_training_and_model_hashes':True,'platform':platform.platform(),'fixed_input_sha256':hashlib.sha256((a.output/'fixed_input_features.json').read_bytes()).hexdigest(),'limitations':['Feature prefix invariance under the current snapshot is not proof of historical vendor vintages, publication timestamps, corporate-action completeness, point-in-time constituent membership, or volume/share units.','Evaluation period has already been observed; this is not a fresh holdout.','Fixed-input inference omits cross-platform retraining and data ingestion.']}
 (a.output/'prefix_audit_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
