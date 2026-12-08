"""Synthetic monthly recovery-ramp prototype; no market data or order execution.

Advancement requires an externally verified prior target. The account engine
and exact target-achievement definition remain outside this prototype.
"""
from dataclasses import dataclass
from datetime import date
from math import isfinite

def target_achieved(target_values: dict[str, float], actual_values: dict[str, float],
                    *, pending_target_buy: bool) -> bool:
    """Check prior positive target values against current marks; no orders are simulated.

    The caller must supply the previous decision's frozen dollar targets and
    current valid close marks. An empty target is not evidence of completion.
    """
    if type(pending_target_buy) is not bool:
        raise ValueError('pending-order status required')
    if not isinstance(target_values, dict) or not isinstance(actual_values, dict):
        raise ValueError('targets and actuals must be dictionaries')
    if not target_values:
        return False
    reached = True
    for symbol, target in target_values.items():
        actual = actual_values.get(symbol)
        if not isinstance(symbol, str) or not symbol:
            raise ValueError('invalid symbol')
        if isinstance(target, bool) or not isinstance(target, (int, float)) or not isfinite(target) or target <= 0:
            raise ValueError('target must be positive and finite')
        if isinstance(actual, bool) or not isinstance(actual, (int, float)) or not isfinite(actual) or actual < 0:
            raise ValueError('actual value missing or invalid')
        if actual < .95 * target:
            reached = False
    return reached and not pending_target_buy

@dataclass(frozen=True)
class RampState:
    phase: str = 'WAITING'
    multiplier: float = 0.0
    last_date: date | None = None
    last_decision_month: tuple[int,int] | None = None

@dataclass(frozen=True)
class RampAction:
    state: RampState
    allow_buys: bool
    target_multiplier: float | None
    reason: str


def step(state: RampState, *, close_date: date, is_month_end: bool,
         no_buy_latched: bool, hard_stopped: bool, released_today: bool,
         market_signal: bool | None,
         prior_target_achieved: bool | None = None) -> RampAction:
    """Apply daily risk priority and monthly recovery checks; caller validates signals.

    When paused, retain last target solely for permitted ordinary sells. On valid
    resumption, restart at 25% and permit ordinary rebalance to that target.
    WAITING returns no recovery target (None), not a liquidation instruction.
    Does not advance a month merely because a fill occurred or execute trades.
    """
    if not isinstance(close_date,date):raise ValueError('invalid close date')
    if state.last_date is not None and close_date<=state.last_date:raise ValueError('dates must increase')
    if state.phase not in {'WAITING','ACTIVE','PAUSED','FULL_PENDING','NORMAL','STOPPED'}:raise ValueError('invalid state')
    if state.multiplier not in {0.,.25,.5,1.}:raise ValueError('invalid multiplier')
    if any(type(x) is not bool for x in (is_month_end,no_buy_latched,hard_stopped,released_today)):
        raise ValueError('risk flags must be boolean')
    if market_signal is not None and type(market_signal) is not bool:raise ValueError('invalid market signal')
    if prior_target_achieved is not None and type(prior_target_achieved) is not bool:raise ValueError('invalid achievement status')
    month=(close_date.year,close_date.month)
    if is_month_end and state.last_decision_month == month:raise ValueError('duplicate monthly decision')
    lastmonth=month if is_month_end else state.last_decision_month
    def outcome(phase,mult,allow,reason):
        target = None if phase == 'WAITING' else mult
        return RampAction(RampState(phase,mult,close_date,lastmonth),allow,target,reason)
    if state.phase=='STOPPED' or hard_stopped:
        return outcome('STOPPED',0.,False,'hard_stop')
    if no_buy_latched:
        if released_today:raise ValueError('cannot be latched and released')
        return outcome('WAITING',0.,False,'no_buy_latched')
    if released_today:
        if not is_month_end or market_signal is not True:raise ValueError('release requires month-end and valid signal')
        return outcome('ACTIVE',.25,True,'start_recovery')
    if state.phase=='WAITING':return outcome('WAITING',0.,False,'awaiting_qualified_release')
    if state.phase=='NORMAL':return outcome('NORMAL',1.,True,'normal_mode')
    if not is_month_end:
        return outcome(state.phase,state.multiplier,state.phase in {'ACTIVE','FULL_PENDING'},'no_monthly_decision')
    if market_signal is None:raise ValueError('missing required recovery signal')
    if not market_signal:return outcome('PAUSED',state.multiplier,False,'signal_lost')
    if state.phase=='PAUSED':return outcome('ACTIVE',.25,True,'restart_at_25')
    if state.phase not in {'ACTIVE','FULL_PENDING'}:raise ValueError('invalid recovery transition')
    if state.last_decision_month:
        prior=state.last_decision_month[0]*12+state.last_decision_month[1]
        current=month[0]*12+month[1]
        if current!=prior+1:raise ValueError('missing monthly decision during recovery')
    if prior_target_achieved is None:raise ValueError('prior target achievement required')
    if not prior_target_achieved:return outcome(state.phase,state.multiplier,True,'hold_until_target_achieved')
    if state.phase=='FULL_PENDING':return outcome('NORMAL',1.,True,'recovery_completed')
    next_mult={.25:.5,.5:1.}.get(state.multiplier)
    if next_mult is None:raise ValueError('invalid active multiplier')
    return outcome('FULL_PENDING' if next_mult==1. else 'ACTIVE',next_mult,True,'advance_recovery')


def settle_recovery_target(target_values, close_values, desired_shares, held_shares):
    """Simulate month-end cancellation after prior target reaches 95%.

    Desired shares are the legacy engine's intended quantities, not broker orders.
    The caller must provide all symbols, previous decision's fixed USD targets,
    last close marks, and contemporaneous shares. No live cancellation is implied.
    Sells are preserved. Empty targets do not advance or cancel any orders.
    """
    if not isinstance(desired_shares, dict) or not isinstance(held_shares, dict):
        raise ValueError('share maps required')
    if set(desired_shares) != set(held_shares) or not set(target_values).issubset(held_shares):
        raise ValueError('complete, matching symbol maps required')
    for values in (desired_shares, held_shares):
        if any(type(q) is not int or q < 0 for q in values.values()):
            raise ValueError('shares must be nonnegative integers')
    # Validate all inputs before touching any desired quantity.
    reached = target_achieved(target_values, close_values, pending_target_buy=False)
    result = dict(desired_shares)
    canceled = {}
    if reached:
        for symbol in result:
            if result[symbol] > held_shares[symbol]:
                canceled[symbol] = result[symbol] - held_shares[symbol]
                result[symbol] = held_shares[symbol]
    return result, canceled, reached
