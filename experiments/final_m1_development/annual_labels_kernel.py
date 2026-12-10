"""As-of monthly label prototype. No I/O and no holdout authorization.

All inputs must already use a documented, internally consistent price/share
basis. Corporate actions require a separate reviewed conversion; nonzero split
rows are rejected rather than silently mishandled.
"""
import numpy as np
import pandas as pd
import exchange_calendars as xcals


def completed_monthly_labels(panel, *, decision_date, symbols):
    cutoff = pd.Timestamp(decision_date)
    if cutoff not in (pd.Timestamp('2023-12-29'), pd.Timestamp('2024-12-31')):
        raise ValueError('unsupported annual decision cutoff')
    if len(symbols) != 20 or len(set(symbols)) != 20:
        raise ValueError('expected 20 distinct symbols')
    required = {'date', 'symbol', 'open', 'dividend', 'capital_gain', 'split', 'cash_rate'}
    if not required.issubset(panel.columns):
        raise ValueError('missing required input columns')
    # Data after cutoff is never used in the returned labels or checks. Callers
    # remain responsible for the data's historical vintage and split basis.
    frame = panel.copy()
    frame['date'] = pd.to_datetime(frame.date, errors='raise')
    if frame.date.isna().any() or frame.date.dt.tz is not None:
        raise ValueError('dates must be non-null and timezone naive')
    frame = frame[frame.date <= cutoff].copy()
    if frame.empty or frame.duplicated(['date', 'symbol']).any() or set(frame.symbol) != set(symbols):
        raise ValueError('invalid universe or duplicate input')
    if not frame.cash_rate.eq(0).all():
        raise ValueError('cash0 contract required')
    for col in ('open', 'dividend', 'capital_gain', 'split'):
        values = pd.to_numeric(frame[col], errors='raise').to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError('invalid ' + col)
    if (frame.open <= 0).any():
        raise ValueError('non-positive open')
    if frame['split'].ne(0).any():
        raise ValueError('split events require reviewed normalization')
    days = pd.DatetimeIndex(sorted(frame.date.unique()))
    cal = xcals.get_calendar('XNYS', start=str(days[0].date()), end=str(cutoff.date()))
    sessions = pd.DatetimeIndex(cal.sessions_in_range(days[0], cutoff)).tz_localize(None)
    if not days.equals(sessions) or days[-1] != cutoff:
        raise ValueError('missing or unexpected exchange session')
    for _, group in frame.groupby('date'):
        if set(group.symbol) != set(symbols):
            raise ValueError('incomplete daily cross section')
    ends = pd.Series(days, index=days).groupby(days.to_period('M')).max().tolist()
    indexed = {symbol: group.set_index('date').sort_index() for symbol, group in frame.groupby('symbol')}
    rows = []
    for left, right in zip(ends[:-1], ends[1:]):
        entry_index, exit_index = days.get_loc(left) + 1, days.get_loc(right) + 1
        if exit_index >= len(days) or days[exit_index] >= cutoff:
            continue
        entry, exit_ = days[entry_index], days[exit_index]
        for symbol in sorted(symbols):
            group = indexed[symbol]
            distributions = group.dividend + group.capital_gain
            amount = distributions.loc[(group.index > entry) & (group.index <= exit_)].sum()
            target = (group.loc[exit_, 'open'] + amount) / group.loc[entry, 'open'] - 1
            if not np.isfinite(target):
                raise ValueError('invalid monthly target')
            rows.append({'date': left, 'symbol': symbol, 'entry_date': entry,
                         'label_end': exit_, 'target': float(target), 'cash_return': 0.})
    if not rows:
        raise ValueError('no completed monthly labels')
    return pd.DataFrame(rows).sort_values(['date', 'symbol'], kind='stable').reset_index(drop=True)
