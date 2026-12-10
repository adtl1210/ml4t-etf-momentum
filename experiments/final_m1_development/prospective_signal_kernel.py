"""Pure as-of target selection; no I/O, account execution or holdout runner.

The caller must establish feature provenance, 63-session liquidity units,
exchange month-end, model immutability and a valid evaluation authorization.
This kernel does not by itself establish any of those facts.
"""
import numpy as np
import pandas as pd


def targets_at_decision(frame, *, symbols, feature_columns, decision_time, predictor):
    when = pd.Timestamp(decision_time)
    if when.tzinfo is None:
        raise ValueError('decision timestamp must include timezone')
    if len(symbols)!=20 or len(set(symbols))!=20 or len(feature_columns)!=20 or len(set(feature_columns))!=20:
        raise ValueError('exact 20-symbol and 20-feature contract required')
    if set(feature_columns) & {'symbol','available_at','liquidity63'}:
        raise ValueError('feature names conflict with metadata')
    if hasattr(predictor,'feature_name') and callable(predictor.feature_name):
        if list(predictor.feature_name())!=list(feature_columns):
            raise ValueError('predictor feature order mismatch')
    required={'symbol','available_at','liquidity63',*feature_columns}
    if not required.issubset(frame.columns) or len(frame)!=20 or frame.symbol.duplicated().any():
        raise ValueError('complete unique decision cross section required')
    if set(frame.symbol)!=set(symbols):
        raise ValueError('unexpected universe')
    try:
        if any(pd.Timestamp(value).tzinfo is None for value in frame.available_at):
            raise ValueError('availability timestamps must include timezone')
        available=pd.to_datetime(frame.available_at,utc=True,errors='raise')
    except (TypeError,ValueError) as exc:
        raise ValueError('invalid feature availability timestamp') from exc
    if available.isna().any() or (available>when.tz_convert('UTC')).any():
        raise ValueError('feature or liquidity not available at decision')
    data=frame.sort_values('symbol',kind='stable').copy()
    values=data[feature_columns].to_numpy(dtype=float)
    liquidity=data.liquidity63.to_numpy(dtype=float)
    if not np.isfinite(values).all() or not np.isfinite(liquidity).all() or (liquidity<0).any():
        raise ValueError('invalid features or liquidity')
    scores=np.asarray(predictor.predict(data[feature_columns]),dtype=float)
    if scores.shape!=(20,) or not np.isfinite(scores).all():
        raise ValueError('invalid predictor output')
    data['score']=scores
    eligible=data[(data.score>0)&(data.liquidity63>=5_000_000)].sort_values(
        ['score','symbol'],ascending=[False,True],kind='stable').head(5)
    return {symbol:.2 for symbol in eligible.symbol}
