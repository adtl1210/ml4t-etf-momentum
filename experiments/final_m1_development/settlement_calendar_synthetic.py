"""Calendar-only settlement convention tests; no market data or broker claims.

The research engine releases eligible cash/shares at the next session open
AFTER the standard settlement session. The caller must supply a settlement
calendar; NYSE sessions alone are not proof of a broker's settlement calendar.
"""
from datetime import date


def standard_settlement_business_days(trade_date):
    if not isinstance(trade_date, date):
        raise ValueError('trade date must be a date')
    if trade_date < date(2017, 9, 5):
        return 3
    if trade_date < date(2024, 5, 28):
        return 2
    return 1


def conservative_release_date(trade_date, sessions):
    """Return standard due session and following open under simulator convention."""
    if any(not isinstance(d, date) for d in sessions) or sessions != sorted(set(sessions)):
        raise ValueError('sessions must be sorted unique dates')
    if trade_date not in sessions:
        raise ValueError('trade must occur on a supplied session')
    i = sessions.index(trade_date)
    due_idx = i + standard_settlement_business_days(trade_date)
    if due_idx + 1 >= len(sessions):
        raise ValueError('insufficient forward settlement sessions')
    return sessions[due_idx], sessions[due_idx + 1]
