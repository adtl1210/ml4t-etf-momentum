"""Annual fit kernel for review with invented inputs only; not a holdout runner.

Caller must construct as-of monthly labels and source-vintage-safe features, and
integrate this kernel with the continuous account. No filesystem or network I/O.
"""
import hashlib
import numpy as np
import pandas as pd
from annual_refit_contract import training_rows, training_q80
from fit_development_models_v2 import make_model


def fit_fixed_candidate(frame, monthly_vol, *, decision_date, symbols, features):
    if len(features) != 20 or len(set(features)) != 20:
        raise ValueError('exactly 20 unique ordered features required')
    if set(features) & {'date', 'entry_date', 'label_end', 'symbol', 'target'}:
        raise ValueError('feature conflicts with label metadata')
    if not set(features).issubset(frame.columns):
        raise ValueError('missing feature columns')
    train = training_rows(frame, decision_date, symbols)
    # A complete cross section prevents an unnoticed vendor gap from changing
    # training composition in a given month. Incomplete *future* labels are
    # intentionally ignored, since they are not available at decision time.
    expected = set(symbols)
    if any(set(group.symbol) != expected for _, group in train.groupby('date')):
        raise ValueError('incomplete eligible monthly cross section')
    matrix = train[features].to_numpy(dtype=float)
    if np.isinf(matrix).any():
        raise ValueError('infinite training feature')
    q80 = training_q80(monthly_vol, train, decision_date)
    model = make_model('LightGBM', 20)
    model.fit(train[features], train.target)
    model_digest = hashlib.sha256(model.booster_.model_to_string().encode()).hexdigest()
    training_digest = hashlib.sha256(pd.util.hash_pandas_object(
        train[['date','symbol','label_end','target',*features]], index=False).values.tobytes()).hexdigest()
    return model, {'decision_date': str(decision_date), 'row_count': len(train),
                   'model_sha256': model_digest, 'training_values_sha256': training_digest,
                   'last_label_end': str(train.label_end.max().date()),
                   'last_training_decision': str(train.date.max().date()),
                   'training_q80': q80, 'min_child_samples': 20,
                   'risk_candidate': 'C', 'feature_order': list(features)}
