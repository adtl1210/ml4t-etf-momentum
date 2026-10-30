"""Proportional all-in scenario costs; not a verified broker fee schedule.

A USD 10,000 purchase at 5 bps costs USD 5. Selling USD 10,000 of QQQ
and buying USD 10,000 of GLD costs USD 10 (two legs). Input turnover
must be the sum of absolute traded notionals, not net portfolio flow.
The cash engine must enforce affordability including these costs.
"""
import math


def transaction_cost(traded_notional_usd, per_leg_bps=5.0):
    """Return USD cost for nonnegative absolute executed notional."""
    notional, bps = float(traded_notional_usd), float(per_leg_bps)
    if not math.isfinite(notional) or not math.isfinite(bps) or min(notional, bps) < 0:
        raise ValueError('Notional and bps must be finite and nonnegative')
    return notional * bps / 10000.0
