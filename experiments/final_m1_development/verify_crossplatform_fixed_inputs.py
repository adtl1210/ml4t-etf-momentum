"""Compare LightGBM inference and selected symbols across platforms.

Input features are encoded as IEEE-754 hexadecimal strings so that CSV parsing
is not confounded with model inference. This does not test historical PIT,
feature computation, training, account execution or independent source truth.
"""
import argparse,hashlib,json,platform,sys
from pathlib import Path
import lightgbm as lgb
import numpy as np
import pandas as pd

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--models',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 data=json.loads(a.fixture.read_text()); features=data['feature_order']; rows=pd.DataFrame(data['rows']);out=[];models={};fail=[]
 for year,expect in data['model_sha256'].items():
  f=a.models/f'reconstructed_{year}_lightgbm.txt'
  if sha(f)!=expect:raise ValueError('Model file hash mismatch: '+year)
  models[year]=lgb.Booster(model_file=str(f))
 for day,g in rows.groupby('date',sort=True):
  g=g.sort_values('symbol',kind='stable').copy();year='2024' if day<'2024-12-31' else '2025';arr=np.array([[float.fromhex(v) for v in row] for row in g.features_hex],dtype=float);scores=models[year].predict(pd.DataFrame(arr,columns=features),num_threads=1);ref=np.array([float.fromhex(v) for v in g.score_hex]);err=np.abs(scores-ref)
  if not np.allclose(scores,ref,rtol=1e-9,atol=1e-10):fail.append(day+' predictions exceed tolerance')
  liq=np.array([float.fromhex(v) for v in g.liquidity63_hex]);ranked=pd.DataFrame({'symbol':g.symbol.values,'score':scores,'liq':liq});chosen=ranked[(ranked.score>0)&(ranked.liq>=5_000_000)].sort_values(['score','symbol'],ascending=[False,True],kind='stable').head(5).symbol.tolist();expected=g.loc[g.chosen,'symbol'].tolist()
  if sorted(chosen)!=sorted(expected):fail.append(day+' selected symbols differ')
  out.append({'date':day,'max_abs_score_difference':float(err.max()),'selected_symbols':chosen,'reference_selected_symbols':expected,'selection_match':sorted(chosen)==sorted(expected)})
 result={'classification':'FIXED_INPUT_MODEL_INFERENCE_ONLY_NOT_END_TO_END_REPRODUCIBILITY','status':'FAIL' if fail else 'PASS','platform':platform.platform(),'python':sys.version,'numpy':np.__version__,'pandas':pd.__version__,'lightgbm':lgb.__version__,'input_sha256':sha(a.fixture),'model_sha256':data['model_sha256'],'tolerances':{'absolute':1e-10,'relative':1e-9},'rows':int(len(rows)),'decision_months':len(out),'max_abs_score_difference':max(x['max_abs_score_difference'] for x in out),'failures':fail,'months':out,'limits':['Compares fixed reconstructed model inference and eligibility selections only; does not rerun feature engineering, training, data acquisition, fills, NAV, or cross-platform sensitivity of model search.','The snapshot, model, thresholds and evaluation period are retrospective and not point-in-time certified.']}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));return 1 if fail else 0
if __name__=='__main__':sys.exit(main())
