"""Restricted and payable dividend receivables; no external data access."""
from dataclasses import dataclass
from datetime import date
from math import isfinite

@dataclass(frozen=True)
class Claim:
    symbol: str
    ex_date: date
    amount: float
    payable_date: date | None

class DividendLedger:
    """Book on ex-date, release on first simulated session at/after proven pay date.

    Caller must provide verified event mapping and holdings before ex-date trades.
    Unknown pay dates remain in claims for the complete account path.
    """
    def __init__(self):
        self._pending=[];self._booked=set();self._last_session=None
    def book(self, symbol, ex_date, amount, payable_date=None):
        if not symbol or not isinstance(ex_date,date) or not isfinite(amount) or amount<0:
            raise ValueError('Invalid dividend claim')
        if payable_date is not None and (not isinstance(payable_date,date) or payable_date<ex_date):
            raise ValueError('Invalid pay date')
        if self._last_session is None or ex_date!=self._last_session:
            raise ValueError('Claim must be booked on the current session')
        key=(symbol,ex_date)
        if key in self._booked:raise ValueError('Duplicate event')
        self._booked.add(key)
        if amount and payable_date is not None and payable_date<=ex_date:
            return float(amount)
        if amount:self._pending.append(Claim(symbol,ex_date,float(amount),payable_date))
        return 0.0
    def advance(self, session):
        if not isinstance(session,date) or (self._last_session is not None and session<=self._last_session):
            raise ValueError('Sessions must be strictly increasing')
        self._last_session=session
        due=[c for c in self._pending if c.payable_date is not None and c.payable_date<=session]
        self._pending=[c for c in self._pending if c.payable_date is None or c.payable_date>session]
        return sum(c.amount for c in due),tuple(due)
    @property
    def outstanding(self):return sum(c.amount for c in self._pending)
    @property
    def unresolved(self):return sum(c.amount for c in self._pending if c.payable_date is None)
