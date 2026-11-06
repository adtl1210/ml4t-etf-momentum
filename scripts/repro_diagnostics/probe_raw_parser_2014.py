"""Development-only comparison of two CSV parsers; no files are overwritten."""
from pathlib import Path
import sys,importlib.util,json,hashlib,platform
import pandas as pd,numpy as np,lightgbm,optuna,sklearn

root=Path(__file__).resolve().parents[2];sys.path[:0]=[str(root/'src')]
from etfmom.dataset import monthly_dataset
from etfmom.cv import split_fold
from etfmom.models import fit_models
from etfmom.features import FEATURES
spec=importlib.util.spec_from_file_location('build_dataset',root/'scripts/build_dataset.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
mode=sys.argv[1];out=Path(sys.argv[2])
if mode not in ('high','round_trip'):raise ValueError('invalid float parser')
if out.exists():raise ValueError('use a new output file')
def load_raw(symbol):
    df=pd.read_csv(root/'data/raw/development'/f'{symbol}_2006_2023.csv',index_col=0,float_precision=mode)
    df.index=pd.to_datetime(df.index,utc=True).tz_convert('America/New_York').tz_localize(None).normalize()
    if df.index.max()>=pd.Timestamp('2024-01-01') or df.index.duplicated().any() or df['Stock Splits'].ne(0).any():raise ValueError('invalid inputs')
    return df.sort_index()
mod.load_raw=load_raw
reference=pd.read_parquet(root/'data/processed/panel.parquet')
sessions=pd.DatetimeIndex(sorted(reference.date.unique()));sessions.name='date'
panel=pd.concat([mod.build_symbol(s,sessions) for s in mod.SYMBOLS]).reset_index()
panel['cash_rate']=0.;panel=panel.sort_values(['date','symbol'],kind='stable').reset_index(drop=True)
assert panel.date.max()<pd.Timestamp('2024-01-01') and panel[['date','symbol']].equals(reference[['date','symbol']])
checks={}
for name in ['open','high','low','close','volume','dividend','capital_gain','ret_cc','ret_oo','dollar_volume']:
 a=panel[name].to_numpy(dtype=float);b=reference[name].to_numpy(dtype=float);delta=np.abs(a-b)
 checks[name]={'unequal_values':int(np.count_nonzero(a!=b)),'max_abs_difference':float(np.max(delta))}
_,monthly=monthly_dataset(panel);parts=split_fold(monthly,2014);config=json.loads((root/'setup.yaml').read_text());models,rows=fit_models(parts,config['models'],2014)
trials=[r for r in rows if r['model']=='LightGBM'];best=min(trials,key=lambda r:r['inner_mae']);outer=parts['outer'];pred=models['LightGBM'].predict(outer[FEATURES])
result={'mode':mode,'versions':{'python':sys.version,'platform':platform.platform(),'pandas':pd.__version__,'numpy':np.__version__,'lightgbm':lightgbm.__version__,'optuna':optuna.__version__,'sklearn':sklearn.__version__},'ref_panel_sha256':hashlib.sha256((root/'data/processed/panel.parquet').read_bytes()).hexdigest(),'raw_difference_summary':checks,'trials':trials,'best_trial':best['trial'],'first_prediction':float(pred[0]),'holdout_accessed':False}
out.write_text(json.dumps(result,indent=2)+'\n');print(mode,'best',best['trial'],'first',float(pred[0]))
