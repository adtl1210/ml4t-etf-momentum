"""Synthetic monthly recovery-ramp prototype; no market data or order execution.

Full-exposure exit behavior and whether advancement depends on fills require the
coordinator's decisions. This prototype stops at FULL_PENDING for review.
"""
from dataclasses import dataclass
from datetime import date
from math import isfinite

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
         market_signal: bool | None) -> RampAction:
    """Apply daily risk priority and monthly recovery checks; caller validates signals.

    When paused, retain last target solely for permitted ordinary sells. On valid
    resumption, restart at 25% and permit ordinary rebalance to that target.
    WAITING returns no recovery target (None), not a liquidation instruction.
    Does not advance a month merely because a fill occurred or execute trades.
    """
    if not isinstance(close_date,date):raise ValueError('invalid close date')
    if state.last_date is not None and close_date<=state.last_date:raise ValueError('dates must increase')
    if state.phase not in {'WAITING','ACTIVE','PAUSED','FULL_PENDING','STOPPED'}:raise ValueError('invalid state')
    if state.multiplier not in {0.,.25,.5,1.}:raise ValueError('invalid multiplier')
    if any(type(x) is not bool for x in (is_month_end,no_buy_latched,hard_stopped,released_today)):
        raise ValueError('risk flags must be boolean')
    if market_signal is not None and type(market_signal) is not bool:raise ValueError('invalid market signal')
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
    if not is_month_end:
        return outcome(state.phase,state.multiplier,state.phase == 'ACTIVE','no_monthly_decision')
    if state.phase=='FULL_PENDING':
        raise ValueError('post-100-percent policy not yet approved')
    if market_signal is None:raise ValueError('missing required recovery signal')
    if not market_signal:return outcome('PAUSED',state.multiplier,False,'signal_lost')
    if state.phase=='PAUSED':return outcome('ACTIVE',.25,True,'restart_at_25')
    if state.phase!='ACTIVE':raise ValueError('invalid recovery transition')
    if state.last_decision_month:
        prior=state.last_decision_month[0]*12+state.last_decision_month[1]
        current=month[0]*12+month[1]
        if current!=prior+1:raise ValueError('missing monthly decision during recovery')
    next_mult={.25:.5,.5:1.}.get(state.multiplier)
    if next_mult is None:raise ValueError('invalid active multiplier')
    return outcome('FULL_PENDING' if next_mult==1. else 'ACTIVE',next_mult,True,'advance_recovery')
