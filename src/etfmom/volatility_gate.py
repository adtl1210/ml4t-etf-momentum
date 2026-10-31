"""Monthly SPY volatility gate with a threshold frozen from training.

Input is annualized trailing 21-session SPY volatility computed from a
causal return series. Fit one value per monthly training decision, never
five duplicates from the ETF panel, calibration or outer evaluation rows.
"""
import math
from statistics import quantiles


def fit_threshold(training_monthly_vol21):
    """Linear-interpolated 80th percentile, matching numpy/pandas defaults."""
    values = sorted(float(x) for x in training_monthly_vol21)
    if len(values) < 2 or any(not math.isfinite(x) or x < 0 for x in values):
        raise ValueError('Need at least two finite nonnegative training observations')
    return quantiles(values, n=5, method='inclusive')[3]


def exposure_multiplier(decision_vol21, threshold):
    """Strictly above threshold halves targets; equality keeps full budget.

Decision volatility is known after month-end close; orders execute no
sooner than the next session open. No intraday same-bar fill is assumed.
"""
    v, q = float(decision_vol21), float(threshold)
    if any(not math.isfinite(x) or x < 0 for x in (v, q)):
        raise ValueError('Volatility and threshold must be finite and nonnegative')
    return 0.5 if v > q else 1.0
