"""Monthly expanding walk-forward with exact label-end purging.

Outer years2013-2023. Reserve12 eligible decisions for calibration and,
within the preceding fit history,24 decisions for chronological tuning.
Hyperparameters use tuning only; final estimator uses fit history only.
"""
import pandas as pd


def _before(frame, cut):
    return frame.loc[(frame.date < cut) & (frame.label_end < cut)].copy()


def split_fold(frame, year):
    if not 2013 <= year <= 2023:
        raise ValueError('Development outer year must be2013-2023')
    if frame[['date','entry_date','label_end']].isna().any().any():
        raise ValueError('Missing event dates')
    if (frame.label_end >= pd.Timestamp('2024-01-01')).any():
        raise ValueError('Development labels may not use holdout endpoints')
    if frame.duplicated(['date','symbol']).any():
        raise ValueError('Duplicate panel observation')
    if not ((frame.date < frame.entry_date) & (frame.entry_date < frame.label_end)).all():
        raise ValueError('Invalid decision/entry/exit chronology')
    outer = frame.loc[frame.date.dt.year.eq(year)].copy()
    if outer.empty:
        raise ValueError('Empty outer fold')
    available = _before(frame, outer.date.min())
    dates = sorted(available.date.unique())
    if len(dates) < 38:
        raise ValueError('Insufficient past for tuning and calibration')
    cal = available.loc[available.date.isin(dates[-12:])].copy()
    fit = _before(available, cal.date.min())
    tuning_dates = sorted(fit.date.unique())[-24:]
    if len(tuning_dates) != 24:
        raise ValueError('Need24 tuning decisions')
    tuning = fit.loc[fit.date.isin(tuning_dates)].copy()
    train = _before(fit, tuning.date.min())
    if train.date.nunique() < 24:
        raise ValueError('Need at least24 inner training decisions')
    return {'inner_train':train, 'inner_validation':tuning,
            'final_fit':fit, 'calibration':cal, 'outer':outer}


def summarize_fold(parts, year):
    row = {'year':year}
    for name, block in parts.items():
        row.update({name+'_start':block.date.min(),name+'_end':block.date.max(),
                    name+'_max_label_end':block.label_end.max(),
                    name+'_months':block.date.nunique(),name+'_rows':len(block)})
    row['purge_rule']='label_end strictly before next partition first decision'
    return row
