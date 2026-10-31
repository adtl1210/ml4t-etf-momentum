"""Frequency-consistent PSR/DSR sensitivity and dependent bootstrap Sharpe CI.

IID moment formulas are heuristics; bootstrap is separately block-based.
DSR requires declared effective trials and cross-candidate Sharpe variance;
nominal fit count is not silently equated to independent trials.
"""
import numpy as np
from scipy.stats import skew,kurtosis,norm
EULER=.5772156649015329

def sharpe(r,periods=252):
    r=np.asarray(r,float);sd=np.std(r,ddof=1)
    return float(np.mean(r)/sd*np.sqrt(periods)) if sd>0 else 0.

def psr(r,benchmark_sr=0.):
    r=np.asarray(r,float);n=len(r);sd=np.std(r,ddof=1)
    if n<4 or sd<=0:return float('nan')
    sr=np.mean(r)/sd;k=kurtosis(r,fisher=False,bias=False);s=skew(r,bias=False)
    v=1-s*sr+(k-1)/4*sr**2
    return float(norm.cdf((sr-benchmark_sr)*np.sqrt(n-1)/np.sqrt(v))) if v>0 else float('nan')

def expected_max_sr(sr_variance,n_eff):
    if n_eff<1 or sr_variance<0:raise ValueError('Invalid effective trials/variance')
    if n_eff==1:return 0.
    return float(np.sqrt(sr_variance)*((1-EULER)*norm.ppf(1-1/n_eff)+EULER*norm.ppf(1-1/(n_eff*np.e))))

def min_track_record(r,benchmark_sr=0.,confidence=.95):
    r=np.asarray(r,float);sd=np.std(r,ddof=1)
    if sd<=0:return float('inf')
    sr=np.mean(r)/sd
    if sr<=benchmark_sr:return float('inf')
    v=1-skew(r,bias=False)*sr+(kurtosis(r,fisher=False,bias=False)-1)/4*sr**2
    return float(1+v*(norm.ppf(confidence)/(sr-benchmark_sr))**2)

def block_sharpe_ci(r,replicates=500,block=20,seed=42):
    r=np.asarray(r,float);n=len(r);rng=np.random.default_rng(seed);values=[]
    for _ in range(replicates):
        starts=rng.integers(0,n,size=int(np.ceil(n/block)))
        indices=np.concatenate([(s+np.arange(block))%n for s in starts])[:n]
        values.append(sharpe(r[indices]))
    return np.quantile(values,[.025,.975]).tolist()
