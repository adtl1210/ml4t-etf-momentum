"""Seeded inner-MAE selection; no calibration/outer fitting."""
import numpy as np
from sklearn.base import BaseEstimator,TransformerMixin
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from lightgbm import LGBMRegressor,early_stopping
import optuna
optuna.logging.set_verbosity(optuna.logging.WARNING)
from .features import FEATURES
class Winsorizer(TransformerMixin,BaseEstimator):
    def fit(self,X,y=None):
        self.low_=np.quantile(X,.01,axis=0);self.high_=np.quantile(X,.99,axis=0);return self
    def transform(self,X):return np.clip(np.asarray(X),self.low_,self.high_)

def fit_models(parts,config,year):
    train,inner,fit=parts['inner_train'],parts['inner_validation'],parts['final_fit']
    search=[];best=None
    for i,alpha in enumerate(config['ridge_alphas']):
        model=Pipeline([('winsor',Winsorizer()),('scale',StandardScaler()),('model',Ridge(alpha=alpha))])
        model.fit(train[FEATURES],train.target);mae=float(mean_absolute_error(inner.target,model.predict(inner[FEATURES])))
        search.append(dict(year=year,model='Ridge',trial=i,alpha=alpha,inner_mae=mae))
        if best is None or mae<best[0]:best=(mae,alpha)
    ridge=Pipeline([('winsor',Winsorizer()),('scale',StandardScaler()),('model',Ridge(alpha=best[1]))]).fit(fit[FEATURES],fit.target)
    lc=config['lightgbm'];w=Winsorizer().fit(train[FEATURES]);x=w.transform(train[FEATURES]);v=w.transform(inner[FEATURES])
    def objective(trial):
        depth=trial.suggest_int('max_depth',2,3)
        params=dict(max_depth=depth,num_leaves=trial.suggest_int('num_leaves',3,2**depth),min_child_samples=trial.suggest_categorical('min_child_samples',lc['min_child_samples']),reg_lambda=trial.suggest_categorical('reg_lambda',lc['lambda_l2']))
        model=LGBMRegressor(objective='regression_l1',learning_rate=lc['learning_rate'],n_estimators=lc['n_estimators_cap'],random_state=config['seed'],n_jobs=1,verbosity=-1,deterministic=True,force_col_wise=True,**params)
        model.fit(x,train.target,eval_set=[(v,inner.target)],callbacks=[early_stopping(lc['early_stopping_rounds'],verbose=False)])
        mae=float(mean_absolute_error(inner.target,model.predict(v)));trial.set_user_attr('best_iteration',model.best_iteration_)
        search.append(dict(year=year,model='LightGBM',trial=trial.number,inner_mae=mae,**params,best_iteration=model.best_iteration_))
        return mae
    study=optuna.create_study(direction='minimize',sampler=optuna.samplers.TPESampler(seed=config['seed']))
    study.optimize(objective,n_trials=lc['optuna_trials_per_fold'])
    n=max(1,study.best_trial.user_attrs['best_iteration']);params=study.best_params
    light=Pipeline([('winsor',Winsorizer()),('model',LGBMRegressor(objective='regression_l1',learning_rate=lc['learning_rate'],n_estimators=n,random_state=config['seed'],n_jobs=1,verbosity=-1,deterministic=True,force_col_wise=True,**params))]).fit(fit[FEATURES],fit.target)
    return {'Ridge':ridge,'LightGBM':light},search
