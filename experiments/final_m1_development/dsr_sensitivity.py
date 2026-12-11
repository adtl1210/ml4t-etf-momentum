"""Post-observation DSR assumption grid, not a certified trial count.

Inputs are the four v2 development NAVs, not evaluation-period NAVs. The grid
illustrates dependence on an assumed effective N and partial Sharpe variance;
it must not be interpreted as a discovered independent-trial count.
"""
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm,skew,kurtosis

def expected_max(n, trial_std):
    if n==1:return 0.
    if n<2 or trial_std<0:raise ValueError('invalid n or standard deviation')
    gamma=0.5772156649015329
    return trial_std*((1-gamma)*norm.ppf(1-1/n)+gamma*norm.ppf(1-math.exp(-1)/n))

def probability_sharpe(sr,benchmark,n,skewness,kurtosis_raw):
    variance=1-skewness*sr+(kurtosis_raw-1)*sr*sr/4
    if n<2 or variance<=0:raise ValueError('invalid PSR terms')
    return float(norm.cdf((sr-benchmark)*math.sqrt(n-1)/math.sqrt(variance)))

def main():
 p=argparse.ArgumentParser();p.add_argument('--nav-dir',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 names=['Rule_skip21','TSMOM_full252','Ridge','LightGBM'];frames={};hashes={}
 for n in names:
  f=a.nav_dir/('nested_timing_v2_20261209_'+n)/'nav.csv';raw=f.read_bytes();hashes[n]=hashlib.sha256(raw).hexdigest();x=pd.read_csv(f,parse_dates=['date']);assert x.date.is_monotonic_increasing and not x.date.duplicated().any() and (x.nav>0).all();frames[n]=x.set_index('date').nav
 expected=frames[names[0]].index
 assert all(expected.equals(frames[n].index) for n in names)
 returns=pd.concat({n:frames[n].pct_change().dropna() for n in names},axis=1)
 assert np.isfinite(returns.to_numpy()).all()
 sr=returns.mean()/returns.std(ddof=1);sigma=float(sr.std(ddof=1));selected=returns.LightGBM
 T=len(selected); obs=float(sr.LightGBM);g3=float(skew(selected,bias=False));g4=float(kurtosis(selected,fisher=False,bias=False))
 table=[]
 for n in [1,3,4,10,33,100]:
  b=expected_max(n,sigma);table.append({'assumed_effective_n':n,'null_max_sharpe_per_day':b,'null_max_sharpe_annualized_sqrt252':b*math.sqrt(252),'illustrative_psr_or_dsr':probability_sharpe(obs,b,T,g3,g4)})
 result={'classification':'POST_OBSERVATION_ASSUMPTION_SENSITIVITY_NOT_OFFICIAL_DSR','source':'Bailey and Lopez de Prado (2014), https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf','returns':'daily NAV percent changes, zero cash, net of simulated fees, sample standard deviation ddof=1','range':{'first_nav':str(expected[0].date()),'last_nav':str(expected[-1].date()),'daily_returns':T},'candidate_sharpe_per_day':{k:float(v) for k,v in sr.items()},'candidate_sharpe_annualized_sqrt252':{k:float(v*math.sqrt(252)) for k,v in sr.items()},'sample_trial_sharpe_sd_per_day':sigma,'selected':'LightGBM','selected_skew_unbiased':g3,'selected_kurtosis_pearson_unbiased':g4,'selected_daily_lag1_autocorrelation':float(selected.autocorr(lag=1)),'scenarios':table,'limitations':['The four displayed candidate Sharpe ratios are dependent and only a partial, post-observation search inventory.','Each effective N is hypothetical, not an estimate of the real number of independent trials.','Expected maximum uses an iid zero-mean normal Sharpe approximation, particularly approximate at low N.','The conventional PSR formula does not correct serial dependence; daily returns need not be iid.','Historical data and universe are not point-in-time certified; the development study was repeatedly observed.','A probability from this assumption grid is not an official project DSR or a guarantee of future performance.'],'input_sha256':hashes}
 a.out.parent.mkdir(parents=True,exist_ok=True)
 if a.out.exists():raise FileExistsError(a.out)
 a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
