"""Development-only diagnostic on M4's saved monthly CSV; no holdout data."""
import sys,json,hashlib,platform
from pathlib import Path
import pandas as pd
import lightgbm,optuna,numpy,sklearn
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'src'))
from etfmom.cv import split_fold
from etfmom.models import fit_models
from etfmom.features import FEATURES
p=Path(sys.argv[1])
out=Path(sys.argv[2])
if out.exists():raise ValueError('use a new output file')
precision=sys.argv[3] if len(sys.argv)>3 else 'high'
data=pd.read_csv(p,parse_dates=['date','entry_date','label_end'],float_precision=precision)
if data[['date','entry_date','label_end']].max().max()>=pd.Timestamp('2024-01-01'):raise SystemExit('Refuse holdout dates')
parts=split_fold(data,2014);cfg=json.loads((root/'setup.yaml').read_text());models,rows=fit_models(parts,cfg['models'],2014)
trials=[r for r in rows if r['model']=='LightGBM'];best=min(trials,key=lambda x:x['inner_mae']);outer=parts['outer'];pred=models['LightGBM'].predict(outer[FEATURES])
result={'source':p.name+' development monthly CSV; serialized round trip, not original in-memory panel','float_precision':precision,'input_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'platform':platform.platform(),'python':sys.version,'versions':{'lightgbm':lightgbm.__version__,'optuna':optuna.__version__,'numpy':numpy.__version__,'pandas':pd.__version__,'scikit_learn':sklearn.__version__},'trials':trials,'best_trial':best['trial'],'first_prediction':{'date':str(outer.date.iloc[0].date()),'symbol':outer.symbol.iloc[0],'value':float(pred[0])},'holdout_accessed':False}
out.write_text(json.dumps(result,indent=2)+'\n');print('best trial',best['trial'],'first prediction',float(pred[0]))
