"""M2-08: trading cost per rebalance as a fraction of NAV.

For a weight change dw_i executed at open price P_i:
    half-spread cost  = |dw_i| * half_spread_bp_i / 1e4
    commission        = |dw_i| * NAV / P_i shares * $0.0035 / NAV = |dw_i| * 0.0035 / P_i
Both are proportional to |dw|, so the cost fraction does not depend on the NAV level.
"""
from collections.abc import Mapping

COMMISSION_PER_SHARE = 0.0035


def trade_cost(target: Mapping[str, float], current: Mapping[str, float], prices: Mapping[str, float] | None = None,
               half_spread_bp: float | Mapping[str, float] = 5.0,
               commission_per_share: float = COMMISSION_PER_SHARE) -> float:
    """Cost (fraction of NAV) of moving from `current` to `target` weights at the given open prices.

    >>> round(trade_cost({"SPY": 0.5, "TLT": 0.5}, {}, {"SPY": 400.0, "TLT": 100.0}, half_spread_bp=5), 6)
    0.000522
    """
    cost = 0.0
    for sym in set(target) | set(current):
        dw = abs(target.get(sym, 0.0) - current.get(sym, 0.0))
        if dw == 0:
            continue
        hs = half_spread_bp[sym] if isinstance(half_spread_bp, Mapping) else half_spread_bp
        cost += dw * hs / 1e4
        if prices is not None and commission_per_share:
            cost += dw * commission_per_share / prices[sym]
    return cost
