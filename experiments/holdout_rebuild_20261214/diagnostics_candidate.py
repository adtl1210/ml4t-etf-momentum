"""Prespecified diagnostics from one completed account calculation; no download."""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr


def labels_and_ic(bars,scores):
    data=bars.copy();data['date']=pd.to_datetime(data.date);days=pd.DatetimeIndex(sorted(data.date.unique()))
    months=pd.Series(days,index=days).groupby(days.to_period('M')).max()
    indexed={name:g.set_index('date').sort_index() for name,g in data.groupby('ticker')}
    rows=[]
    for day,group in scores.groupby('date',sort=True):
        following=months[months>day]
        if following.empty:continue
        e=days.get_loc(day)+1;x=days.get_loc(following.iloc[0])+1
        if e>=len(days) or x>=len(days):continue
        for row in group.itertuples(index=False):
            g=indexed[row.symbol]
            amount=g.distribution.loc[(g.index>days[e])&(g.index<=days[x])].sum()
            target=(g.loc[days[x],'open']+amount)/g.loc[days[e],'open']-1
            rows.append({'date':day,'symbol':row.symbol,'entry_date':days[e],'label_end':days[x],
                         'target':float(target),'model_score':row.model_score,'rule_score':row.rule_score})
    labels=pd.DataFrame(rows);result={}
    if labels.empty: return labels,{'status':'INSUFFICIENT_COMPLETED_LABELS'}
    for name in ['model_score','rule_score']:
        vals=[]
        for date,g in labels.groupby('date',sort=True):
            ic=float(spearmanr(g[name],g.target).statistic)
            if np.isfinite(ic):vals.append(ic)
        if len(vals)<5:result[name]={'months':len(vals),'mean_ic':None,'nw95':None};continue
        vals=np.asarray(vals);centered=vals-vals.mean();n=len(vals);lag=min(3,n-1)
        variance=float(np.dot(centered,centered)/n)
        for j in range(1,lag+1):variance+=2*(1-j/(lag+1))*float(np.dot(centered[j:],centered[:-j])/n)
        se=np.sqrt(max(variance,0)/n);result[name]={'months':n,'mean_ic':float(vals.mean()),'nw_lag':lag,'nw95':[float(vals.mean()-1.96*se),float(vals.mean()+1.96*se)]}
    return labels,result


def sharpe_ci(nav,*,block=21,iterations=4000,seed=17):
    x=np.asarray(nav.nav,dtype=float);returns=x[1:]/x[:-1]-1;n=len(returns)
    if n<block or not np.isfinite(returns).all():return None
    random=np.random.default_rng(seed);rep=[]
    for _ in range(iterations):
        starts=random.integers(0,n,size=int(np.ceil(n/block)))
        inds=(starts[:,None]+np.arange(block)[None,:])%n
        r=returns[inds.ravel()[:n]];sd=r.std(ddof=1)
        if sd>0:rep.append(float(r.mean()/sd*np.sqrt(252)))
    return [float(x) for x in np.quantile(rep,[.025,.975])] if rep else None
