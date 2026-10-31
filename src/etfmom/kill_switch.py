"""Latched drawdown overlay. Caller supplies previous-session closing NAV.

Create one instance per continuous strategy/account scenario, not per CV year.
This helper sets constraints; the engine must actually execute reductions,
respect settlement/capacity, and carry unfilled liquidation orders forward.
"""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class RiskAction:
    stage: int
    drawdown: float
    investment_multiplier: float
    allow_buys: bool
    liquidate: bool

class StrictKillSwitch:
    def __init__(self, initial_nav):
        initial_nav = float(initial_nav)
        if not math.isfinite(initial_nav) or initial_nav <= 0:
            raise ValueError('Initial NAV must be finite and positive')
        self.peak = initial_nav
        self.stage = 0

    def observe_previous_close(self, nav):
        nav = float(nav)
        if not math.isfinite(nav) or nav < 0:
            raise ValueError('Closing NAV must be finite and nonnegative')
        self.peak = max(self.peak, nav)
        dd = 1.0 - nav / self.peak
        # Compare NAV to peak-scaled boundaries to avoid 10% float cancellation.
        level = next((s for s, loss in [(4,.20),(3,.15),(2,.10),(1,.05)]
                      if nav <= self.peak * (1.0-loss)), 0)
        self.stage = max(self.stage, level)
        return RiskAction(self.stage, dd, 0.0 if self.stage == 4 else
                          (0.5 if self.stage >= 2 else 1.0),
                          self.stage < 3, self.stage == 4)
