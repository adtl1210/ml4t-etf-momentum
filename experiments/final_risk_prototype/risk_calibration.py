"""Standalone synthetic research prototype; does not access market data or holdout."""
from dataclasses import dataclass
import re
from math import isfinite, sqrt
from statistics import mean, stdev

SHARPE_TIE_TOLERANCE = 1e-6
TURNOVER_TIE_TOLERANCE = 1e-6

MAPPINGS = {
    'A': ((.05, .10, .15), (.05, .10, .15)),
    'B': ((.04, .08, .12), (.06, .12, .18)),
    'C': ((.045, .09, .135), (.055, .11, .165)),
}

@dataclass(frozen=True)
class CandidateResult:
    months: tuple[str, ...]
    monthly_returns: tuple[float, ...]
    turnover: float


def validate_months(months: tuple[str, ...]) -> bool:
    if len(months) != 24:
        return False
    indices = []
    for value in months:
        if not isinstance(value, str) or not re.fullmatch(r'[0-9]{4}-(0[1-9]|1[0-2])', value):
            return False
        year, month = (int(part) for part in value.split('-'))
        if year < 1:
            return False
        indices.append(year * 12 + month)
    return all(b == a + 1 for a, b in zip(indices, indices[1:]))


def thresholds(candidate: str, observed_vol: float, fitted_q80: float) -> tuple[float, float, float]:
    if candidate not in MAPPINGS:
        raise ValueError('unknown candidate')
    if not all(isfinite(x) and x >= 0 for x in (observed_vol, fitted_q80)):
        raise ValueError('volatility and threshold must be finite and nonnegative')
    return MAPPINGS[candidate][observed_vol > fitted_q80]


def score(result: CandidateResult, expected_months: tuple[str, ...]) -> float | None:
    """Annualized net monthly Sharpe; inputs and NAV validity are caller's responsibility."""
    if not validate_months(expected_months):
        raise ValueError('expected window must contain 24 consecutive months')
    if result.months != expected_months or len(result.monthly_returns) != 24:
        return None
    if not all(isfinite(x) and x >= -1 for x in result.monthly_returns):
        return None
    if not isfinite(result.turnover) or result.turnover < 0:
        return None
    volatility = stdev(result.monthly_returns)
    if not isfinite(volatility) or volatility <= 0:
        return None
    result_score = sqrt(12) * mean(result.monthly_returns) / volatility
    return result_score if isfinite(result_score) else None


def select(results: dict[str, CandidateResult], expected_months: tuple[str, ...]) -> tuple[str, str]:
    """Select using absolute tolerances relative to the best score and lowest turnover."""
    if set(results) != set(MAPPINGS):
        raise ValueError('provide A, B and C')
    if not validate_months(expected_months):
        raise ValueError('expected window must contain 24 consecutive months')
    scored = {k: s for k, v in results.items() if (s := score(v, expected_months)) is not None}
    if not scored:
        return 'A', 'fallback_no_valid_sharpe'
    best = max(scored.values())
    winners = [k for k, value in scored.items() if best - value <= SHARPE_TIE_TOLERANCE]
    if len(winners) == 1:
        return winners[0], 'highest_sharpe'
    best_turnover = min(results[k].turnover for k in winners)
    winners = [k for k in winners if results[k].turnover - best_turnover <= TURNOVER_TIE_TOLERANCE]
    if len(winners) == 1:
        return winners[0], 'lower_turnover'
    return min(winners), 'ordered_tie'


def normalized_turnover(expected_sessions: tuple[str, ...], daily_nav: dict[str, float],
                        executed_notional: tuple[tuple[str, float], ...]) -> float:
    """Total executed absolute buy+sell notional / mean daily NAV; not annualized.

    Caller supplies and verifies the exchange sessions, trading fills and daily NAV.
    This helper checks exact coverage, not source provenance or trading-calendar validity.
    """
    if not expected_sessions or len(set(expected_sessions)) != len(expected_sessions):
        raise ValueError('expected sessions must be nonempty and unique')
    if tuple(sorted(expected_sessions)) != expected_sessions:
        raise ValueError('expected sessions must be in chronological order')
    if set(daily_nav) != set(expected_sessions):
        raise ValueError('daily NAV must cover exactly the expected sessions')
    nav_values = [daily_nav[day] for day in expected_sessions]
    if not all(isfinite(value) and value > 0 for value in nav_values):
        raise ValueError('NAV must be finite and positive on each session')
    total = 0.0
    for day, amount in executed_notional:
        if day not in daily_nav or not isfinite(amount) or amount < 0:
            raise ValueError('fills require an in-window date and finite nonnegative absolute notional')
        total += amount
    turnover = total / mean(nav_values)
    if not isfinite(turnover):
        raise ValueError('invalid turnover')
    return turnover


def target_controls(*, high_vol: bool, reduced: bool, recovery_multiplier: float,
                    no_buy: bool, hard_stop: bool) -> tuple[float, bool]:
    """Synthetic target controls: multiplier and permission to buy, not an order engine.

    The caller resolves dated risk state, stage thresholds and recovery eligibility. No-buy
    blocks purchases but does not itself set target to zero or force liquidation.
    """
    if recovery_multiplier not in (0.25, 0.5, 1.0):
        raise ValueError('recovery multiplier must be an approved ramp value')
    if hard_stop:
        return (0.0, False)
    multiplier = (0.5 if high_vol else 1.0) * (0.5 if reduced else 1.0) * recovery_multiplier
    return (multiplier, not no_buy)


def fit_vol_q80(training_month_end_vols: tuple[float, ...], min_observations: int = 24) -> float:
    """Linear 80th percentile of caller-supplied training-only vol; no dates checked.

    The default minimum 24 is provisional; the caller must enforce training-only dates,
    sample validity, data vintage and fold boundaries. Missing values fail closed.
    """
    if min_observations < 1 or len(training_month_end_vols) < min_observations:
        raise ValueError('insufficient training observations')
    if not all(isfinite(x) and x >= 0 for x in training_month_end_vols):
        raise ValueError('training vols must be finite and nonnegative')
    ordered = sorted(training_month_end_vols)
    index = (len(ordered) - 1) * .8
    left = int(index)
    right = min(left + 1, len(ordered) - 1)
    return ordered[left] + (ordered[right] - ordered[left]) * (index - left)


def fit_vol_q80_dated(training_observations: tuple[tuple[str, float], ...],
                      train_end: str, next_partition_start: str) -> float:
    """Fit only dated training observations with strict partition separation.

    Caller must separately verify month-end exchange sessions, source provenance,
    fold membership and missing required months: this helper cannot infer them.
    """
    from datetime import date

    def parse(value: str):
        try:
            parsed = date.fromisoformat(value)
        except (ValueError, TypeError) as exc:
            raise ValueError('dates must be YYYY-MM-DD') from exc
        if parsed.isoformat() != value:
            raise ValueError('dates must be YYYY-MM-DD')
        return parsed

    end = parse(train_end)
    later_start = parse(next_partition_start)
    if end >= later_start:
        raise ValueError('training end must precede the next partition')
    dates = [parse(item[0]) for item in training_observations]
    if dates != sorted(dates) or len(set(dates)) != len(dates):
        raise ValueError('training dates must be sorted and unique')
    months = [(item.year, item.month) for item in dates]
    if len(set(months)) != len(months):
        raise ValueError('at most one training observation per month')
    if any(day > end or day >= later_start for day in dates):
        raise ValueError('observation after training end or in later partition')
    return fit_vol_q80(tuple(item[1] for item in training_observations), min_observations=24)


@dataclass(frozen=True)
class NoBuyState:
    trigger_date: str | None = None
    hard_stopped: bool = False


def no_buy_step(state: NoBuyState, *, decision_date: str, drawdown: float,
                no_buy_threshold: float, is_month_end: bool,
                spy_above_ma200: bool, spy_mom63_positive: bool) -> tuple[NoBuyState, bool]:
    """Synthetic single-step no-buy eligibility; does not place or cancel orders.

    Caller provides true NYSE decision dates, observed data and chronological ordering.
    Returns new state and whether the no-buy state has been released this step.
    """
    from datetime import date
    from calendar import monthrange

    def parse(value):
        try:
            day = date.fromisoformat(value)
        except (ValueError, TypeError) as exc:
            raise ValueError('invalid date') from exc
        if day.isoformat() != value:
            raise ValueError('date must be YYYY-MM-DD')
        return day

    day = parse(decision_date)
    if not isfinite(drawdown) or drawdown < 0 or not isfinite(no_buy_threshold) or not 0 < no_buy_threshold < .20:
        raise ValueError('invalid drawdown or no-buy threshold')
    if state.hard_stopped:
        return state, False
    if drawdown >= .20:
        return NoBuyState(state.trigger_date, True), False
    if state.trigger_date is None:
        if drawdown >= no_buy_threshold:
            return NoBuyState(day.isoformat(), False), False
        return state, False
    triggered = parse(state.trigger_date)
    if day < triggered:
        raise ValueError('date precedes no-buy trigger')
    month_index = triggered.year * 12 + triggered.month - 1 + 3
    year, zero_month = divmod(month_index, 12)
    month = zero_month + 1
    wait_end = date(year, month, min(triggered.day, monthrange(year, month)[1]))
    if (is_month_end and day >= wait_end and drawdown < no_buy_threshold
            and spy_above_ma200 and spy_mom63_positive):
        return NoBuyState(), True
    return state, False
