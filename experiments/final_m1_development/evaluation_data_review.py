"""File adapter for a future documented one-shot vendor snapshot.

This function does not download, freeze, or approve evaluation data. It checks
file identity and structure but cannot establish vendor point-in-time quality.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_verified_panel(*, dev_panel, selection_manifest, access_receipt, holdout_dir, split_amendment=None):
    dev_panel=Path(dev_panel); selection_manifest=Path(selection_manifest)
    holdout_dir=Path(holdout_dir);access_receipt=Path(access_receipt)
    manifest=json.loads(selection_manifest.read_text())
    access=json.loads(access_receipt.read_text())
    expected=manifest['data_file_sha256']['panel_corrected.parquet']
    if sha(dev_panel)!=expected:raise ValueError('development panel hash mismatch')
    symbols=manifest['universe']
    if len(symbols)!=20 or len(set(symbols))!=20:raise ValueError('invalid selected universe')
    records=access.get('records',[])
    if access.get('status')!='COMPLETE' or access.get('success_count')!=20 or len(records)!=20:
        raise ValueError('holdout download incomplete')
    if {r.get('symbol') for r in records}!=set(symbols):raise ValueError('holdout universe mismatch')
    dev=pd.read_parquet(dev_panel)
    if dev.date.max()!=pd.Timestamp('2023-12-29') or set(dev.symbol)!=set(symbols):
        raise ValueError('invalid development panel bounds or universe')
    frames=[]
    observed_splits=[]
    if split_amendment is not None:
        if split_amendment.get('share_basis') != 'yahoo_post_split_equivalent_assumed':
            raise ValueError('unsupported split share basis')
        expected_splits=split_amendment.get('expected_split_events')
        if not isinstance(expected_splits,list) or not expected_splits:
            raise ValueError('missing expected split events')
    needed=['date','Open','High','Low','Close','Volume','Dividends','Stock Splits']
    for rec in records:
        symbol=rec['symbol'];path=holdout_dir/(symbol+'_2024_2025.csv')
        if rec.get('status')!='SUCCESS' or not path.is_file() or sha(path)!=rec.get('sha256'):
            raise ValueError('download status or hash mismatch for '+symbol)
        frame=pd.read_csv(path,parse_dates=['date'])
        if not set(needed).issubset(frame):raise ValueError('missing vendor fields for '+symbol)
        if frame.date.isna().any() or frame.date.duplicated().any() or frame.date.min()<pd.Timestamp('2024-01-01') or frame.date.max()>pd.Timestamp('2025-12-31'):
            raise ValueError('invalid vendor dates for '+symbol)
        if not np.isfinite(frame[needed[1:]].to_numpy(dtype=float)).all():raise ValueError('missing vendor observations for '+symbol)
        if (frame[['Open','High','Low','Close','Volume']]<=0).any().any() or (frame.Dividends<0).any():
            raise ValueError('invalid prices, volume or distributions for '+symbol)
        hi=frame[['Open','Close','Low']].max(axis=1)
        lo=frame[['Open','Close','High']].min(axis=1)
        if (frame.High+1e-8<hi).any() or (frame.Low-1e-8>lo).any():
            raise ValueError('inconsistent OHLC for '+symbol)
        events=frame[frame['Stock Splits'].ne(0)]
        if not events.empty and split_amendment is None:
            raise ValueError('split-event price and share basis not reviewed for '+symbol)
        observed_splits.extend({'symbol':symbol,'date':str(row['date'].date()),'factor':float(row['Stock Splits'])}
                               for _,row in events.iterrows())
        part=frame.rename(columns={'Open':'open','High':'high','Low':'low','Close':'close','Volume':'volume',
                                   'Dividends':'dividend','Stock Splits':'split','Capital Gains':'capital_gain'}).copy()
        if 'capital_gain' not in part:part['capital_gain']=0.
        if not np.isfinite(part.capital_gain.to_numpy(dtype=float)).all():raise ValueError('missing capital gains field for '+symbol)
        # Yahoo OHLC/dividends are used in assumed post-split equivalent units.
        # Keep the event audit column; no position re-scaling is applied twice.
        part['vendor_split']=part['split']
        if split_amendment is not None:part['split']=0.
        part['symbol']=symbol;part['cash_rate']=0.
        frames.append(part[['date','symbol','open','high','low','close','volume','dividend','capital_gain','split','vendor_split','cash_rate']])
    if split_amendment is not None:
        key=lambda e:(e['symbol'],e['date'],float(e['factor']))
        if sorted(map(key,observed_splits))!=sorted(map(key,expected_splits)):
            raise ValueError('observed split events differ from the documented amendment')
    columns=['date','symbol','open','high','low','close','volume','dividend','capital_gain','split','cash_rate']
    historical=dev[columns].copy()
    historical['vendor_split']=historical['split']
    if not historical['split'].eq(0).all():raise ValueError('unexpected development split event')
    combined=pd.concat([historical,*frames],ignore_index=True).sort_values(['date','symbol'],kind='stable').reset_index(drop=True)
    combined.attrs['observed_vendor_splits']=observed_splits
    combined.attrs['share_basis']='yahoo_post_split_equivalent_assumed' if split_amendment else 'no_vendor_split_events'
    return combined
