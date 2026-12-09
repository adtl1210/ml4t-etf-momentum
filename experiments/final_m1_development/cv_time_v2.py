"""Development-only folds with separate model tuning and risk selection."""
import pandas as pd


def before(frame, cutoff):
    return frame.loc[(frame.date < cutoff) & (frame.label_end < cutoff)].copy()


def contiguous(dates, count):
    periods = pd.PeriodIndex(pd.DatetimeIndex(dates), freq='M')
    if len(periods) != count or periods.has_duplicates or not periods.equals(pd.period_range(periods[0], periods[-1], freq='M')):
        raise ValueError('expected consecutive unique decision months')


def split_fold_v2(frame, year):
    if not 2013 <= year <= 2023 or frame[['date','entry_date','label_end']].isna().any().any():
        raise ValueError('invalid development fold or missing dates')
    if frame.duplicated(['date','symbol']).any() or (frame.label_end >= pd.Timestamp('2024-01-01')).any():
        raise ValueError('duplicates or holdout labels')
    if not ((frame.date < frame.entry_date) & (frame.entry_date < frame.label_end)).all():
        raise ValueError('invalid label timing')
    outer = frame.loc[frame.date.dt.year.eq(year)].copy()
    if outer.empty:
        raise ValueError('empty outer fold')
    available = before(frame, outer.date.min())
    dates = sorted(available.date.unique())
    risk_dates = dates[-25:]
    contiguous(risk_dates, 25)
    risk = available.loc[available.date.isin(risk_dates)].copy()
    risk_fit = before(available, risk.date.min())
    tune_dates = sorted(risk_fit.date.unique())[-24:]
    contiguous(tune_dates, 24)
    tune = risk_fit.loc[risk_fit.date.isin(tune_dates)].copy()
    train = before(risk_fit, tune.date.min())
    if train.date.nunique() < 24:
        raise ValueError('insufficient model training history')
    return {'inner_train':train, 'inner_validation':tune, 'risk_fit':risk_fit,
            'risk_validation':risk, 'final_fit':available, 'outer':outer}
